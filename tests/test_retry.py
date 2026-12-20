import http.client
import io
import unittest
import urllib.error
from unittest import mock

from leetcode import client
from leetcode.retry import retry


class RetryDecoratorTest(unittest.TestCase):
    def test_succeeds_after_transient_failures(self):
        calls = []

        @retry(attempts=3, base_delay=0)
        def flaky():
            calls.append(1)
            if len(calls) < 3:
                raise TimeoutError("slow")
            return "ok"

        self.assertEqual(flaky(), "ok")
        self.assertEqual(len(calls), 3)

    def test_gives_up_with_last_error(self):
        @retry(attempts=2, base_delay=0)
        def always():
            raise TimeoutError("down")

        with self.assertRaises(TimeoutError):
            always()

    def test_non_retryable_raises_at_once(self):
        calls = []

        @retry(attempts=3, base_delay=0, should_retry=lambda e: False)
        def bad():
            calls.append(1)
            raise ValueError("nope")

        with self.assertRaises(ValueError):
            bad()
        self.assertEqual(len(calls), 1)

    def test_delay_doubles(self):
        sleeps = []

        @retry(attempts=4, base_delay=1.0)
        def fail():
            raise TimeoutError()

        with mock.patch("leetcode.retry.time.sleep", sleeps.append):
            with self.assertRaises(TimeoutError):
                fail()
        self.assertEqual(sleeps, [1.0, 2.0, 4.0])


class TransientTest(unittest.TestCase):
    def test_classification(self):
        def http_error(code):
            return urllib.error.HTTPError("u", code, "msg", {}, io.BytesIO())

        self.assertTrue(client._is_transient(http_error(503)))
        self.assertTrue(client._is_transient(http_error(429)))
        self.assertFalse(client._is_transient(http_error(403)))
        self.assertFalse(client._is_transient(http_error(404)))
        self.assertTrue(client._is_transient(urllib.error.URLError(TimeoutError())))
        self.assertFalse(client._is_transient(urllib.error.URLError(__import__("ssl").SSLError("cert"))))
        self.assertTrue(client._is_transient(http.client.IncompleteRead(b"x", 5)))
        self.assertFalse(client._is_transient(ValueError("bad json")))


class FetchWiringTest(unittest.TestCase):
    def fake_response(self, payload: bytes):
        resp = mock.MagicMock()
        resp.__enter__.return_value = io.BytesIO(payload)
        return resp

    def test_503_then_success(self):
        err = urllib.error.HTTPError("u", 503, "busy", {}, io.BytesIO())
        ok = self.fake_response(b'{"a": 1}')
        with mock.patch.object(client.urllib.request, "urlopen", side_effect=[err, ok]) as opened, \
                mock.patch("leetcode.retry.time.sleep"):
            self.assertEqual(client._fetch_json("https://example.test/x", None), {"a": 1})
        self.assertEqual(opened.call_count, 2)

    def test_403_fails_without_retry(self):
        err = urllib.error.HTTPError("u", 403, "forbidden", {}, io.BytesIO())
        with mock.patch.object(client.urllib.request, "urlopen", side_effect=err) as opened, \
                mock.patch("leetcode.retry.time.sleep"):
            with self.assertRaises(urllib.error.HTTPError):
                client._fetch_json("https://example.test/x", None)
        self.assertEqual(opened.call_count, 1)

    def test_truncated_body_is_retried(self):
        truncated = mock.MagicMock()
        truncated.__enter__.return_value.read.side_effect = http.client.IncompleteRead(b"{", 10)
        ok = self.fake_response(b'{"b": 2}')
        with mock.patch.object(client.urllib.request, "urlopen", side_effect=[truncated, ok]), \
                mock.patch("leetcode.retry.time.sleep"):
            self.assertEqual(client._fetch_json("https://example.test/x", None), {"b": 2})


if __name__ == "__main__":
    unittest.main()

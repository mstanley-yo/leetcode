import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

from leetcode import cli
from leetcode.problem import Problem
from leetcode.repository import ProblemRepository
from leetcode.test_case import TestCase

PROBLEM = Problem(
    number=1,
    title="Two Sum",
    slug="two-sum",
    statement_html="<p>Example.</p>",
    method_name="twoSum",
    python_stub="class Solution:\n    def twoSum(self, nums, target):\n        ",
    testcases=(TestCase(args=([2, 7, 11, 15], 9), expected=[0, 1]),),
    any_order=True,
    tolerance=None,
    param_kinds=("json", "json"),
    return_kind="json",
    table_setup=(),
)


class FakeClient:
    def resolve_slug(self, number):
        return "two-sum"

    def get_question(self, slug):
        return PROBLEM


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        patcher = mock.patch.object(cli, "_repository", lambda: ProblemRepository(self.dir))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)

    def run_cli(self, *argv):
        out = StringIO()
        with redirect_stdout(out):
            code = cli.main(list(argv))
        return code, out.getvalue()

    def test_fetch_writes_named_file_and_does_not_overwrite(self):
        with mock.patch.object(cli, "LeetCodeClient", FakeClient):
            code, out = self.run_cli("fetch", "1")
            self.assertEqual(code, 0)
            target = self.dir / "q1_two_sum.py"
            self.assertTrue(target.is_file())
            self.assertIn(str(target), out)

            target.write_text("# mine\n")
            code, out = self.run_cli("fetch", "1")
            self.assertIn("already exists", out)
            self.assertEqual(target.read_text(), "# mine\n")

    def test_check_passes_on_correct_solution(self):
        with mock.patch.object(cli, "LeetCodeClient", FakeClient):
            self.run_cli("fetch", "1")
        target = self.dir / "q1_two_sum.py"
        text = target.read_text().replace("        pass\n", "        return [0, 1]\n", 1)
        target.write_text(text)
        code, out = self.run_cli("check", str(target))
        self.assertEqual(code, 0)
        self.assertIn("1/1 passed", out)

    def test_check_fails_on_wrong_solution(self):
        with mock.patch.object(cli, "LeetCodeClient", FakeClient):
            self.run_cli("fetch", "1")
        target = self.dir / "q1_two_sum.py"
        target.write_text(target.read_text().replace("        pass\n", "        return [5, 5]\n", 1))
        code, out = self.run_cli("check", str(target))
        self.assertEqual(code, 1)
        self.assertIn("FAIL", out)


if __name__ == "__main__":
    unittest.main()

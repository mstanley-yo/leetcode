import tempfile
import unittest
from pathlib import Path

from leetcode.errors import LeetCodeError
from leetcode.settings import Settings

ROOT = Path("/repo")


class SettingsTest(unittest.TestCase):
    def load(self, text=None):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "lc.toml"
            if text is not None:
                cfg.write_text(text)
            return Settings.load(cfg, ROOT).problems_dir

    def test_default_is_repo_problems(self):
        self.assertEqual(self.load(), ROOT / "problems")

    def test_relative_dir(self):
        self.assertEqual(self.load('[problems]\ndir = "mine"\n'), ROOT / "mine")

    def test_absolute_dir(self):
        self.assertEqual(self.load('[problems]\ndir = "/tmp/x"\n'), Path("/tmp/x"))

    def test_unknown_key_is_error(self):
        with self.assertRaisesRegex(LeetCodeError, "unknown key"):
            self.load('[problems]\ndirr = "x"\n')

    def test_unknown_table_is_error(self):
        with self.assertRaisesRegex(LeetCodeError, "unknown table"):
            self.load('[other]\nx = 1\n')


if __name__ == "__main__":
    unittest.main()

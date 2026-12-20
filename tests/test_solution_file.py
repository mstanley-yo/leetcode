import tempfile
import unittest
from pathlib import Path

from leetcode.errors import LeetCodeError
from leetcode.solution_file import SolutionFile

FIXTURE = """from typing import *

class Solution:
    def twoSum(self, nums, target):
        pass

METHOD = 'twoSum'
PARAM_KINDS = ('json', 'json')
RETURN_KIND = 'json'
TABLE_SETUP = []
ANY_ORDER = False
TOLERANCE = None
TESTCASES = [
    (([2, 7], 9), [0, 1]),
]
"""


class SolutionFileTest(unittest.TestCase):
    def test_reads_constants_without_importing(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "q1_two_sum.py"
            path.write_text(FIXTURE)
            loaded = SolutionFile().load(path)
        self.assertEqual(loaded.method_name, "twoSum")
        self.assertEqual(loaded.param_kinds, ("json", "json"))
        self.assertEqual(loaded.testcases[0].expected, [0, 1])

    def test_old_files_default_to_function_mode(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "q1_two_sum.py"
            path.write_text(FIXTURE)
            loaded = SolutionFile().load(path)
        self.assertEqual((loaded.call_mode, loaded.class_name), ("function", None))

    def test_missing_constant_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bad.py"
            path.write_text("class Solution:\n    pass\n")
            with self.assertRaisesRegex(LeetCodeError, "missing METHOD"):
                SolutionFile().load(path)


if __name__ == "__main__":
    unittest.main()

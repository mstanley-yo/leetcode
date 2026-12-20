import unittest

from leetcode.errors import LeetCodeError
from leetcode.html_examples import build_testcases, parse_outputs, parse_tolerance

TWO_SUM_HTML = """
<p><strong>Example 1:</strong></p>
<p><strong>Input:</strong> <code>nums = [2,7,11,15], target = 9</code></p>
<p><strong>Output:</strong> <code>[0,1]</code></p>
<p><strong>Example 2:</strong></p>
<p><strong>Input:</strong> <code>nums = [3,2,4], target = 6</code></p>
<p><strong>Output:</strong> <code>[1,2]</code></p>
<p>You can return the answer in any order.</p>
"""


class HtmlExamplesTest(unittest.TestCase):
    def test_outputs_in_order(self):
        self.assertEqual(parse_outputs(TWO_SUM_HTML), ["[0,1]", "[1,2]"])

    def test_build_testcases_pairs_inputs_and_outputs(self):
        cases = build_testcases("[2,7,11,15]\n9\n[3,2,4]\n6", 2, ["[0,1]", "[1,2]"])
        self.assertEqual(cases[0].args, ([2, 7, 11, 15], 9))
        self.assertEqual(cases[0].expected, [0, 1])
        self.assertEqual(cases[1].expected, [1, 2])

    def test_build_testcases_rejects_count_mismatch(self):
        with self.assertRaises(LeetCodeError):
            build_testcases("[2,7,11,15]\n9", 2, ["[0,1]", "[1,2]"])

    def test_tolerance_from_statement(self):
        self.assertEqual(parse_tolerance("<p>within 10<sup>-5</sup></p>"), 1e-5)
        self.assertIsNone(parse_tolerance(TWO_SUM_HTML))


if __name__ == "__main__":
    unittest.main()

import unittest

from leetcode.errors import LeetCodeError
from leetcode.html_examples import build_testcases, parse_outputs, parse_tolerance

TWO_SUM_HTML = """
<p><strong>Input:</strong> <code>nums = [2,7,11,15], target = 9</code></p>
<p><strong>Output:</strong> <code>[0,1]</code></p>
<p><strong>Input:</strong> <code>nums = [3,2,4], target = 6</code></p>
<p><strong>Output:</strong> <code>[1,2]</code></p>
<p>You can return the answer in any order.</p>
"""

SECOND_HIGHEST_HTML = """
<pre>
<strong>Input:</strong> 
Employee table:
+----+--------+
| id | salary |
+----+--------+
| 1  | 100    |
+----+--------+
<strong>Output:</strong> 
+---------------------+
| SecondHighestSalary |
+---------------------+
| 200                 |
+---------------------+
</pre>
<pre>
<strong>Output:</strong> 
+---------------------+
| SecondHighestSalary |
+---------------------+
| null                |
+---------------------+
</pre>
"""


class HtmlExamplesTest(unittest.TestCase):
    def test_inline_outputs_in_order(self):
        self.assertEqual(parse_outputs(TWO_SUM_HTML), ["[0,1]", "[1,2]"])

    def test_explanation_in_same_pre_is_not_part_of_output(self):
        html = "<pre>\n<strong>Output:</strong> [7,0,8]\n<strong>Explanation:</strong> 342 + 465 = 807.\n</pre>"
        self.assertEqual(parse_outputs(html), ["[7,0,8]"])

    def test_grid_outputs_are_captured_whole(self):
        outputs = parse_outputs(SECOND_HIGHEST_HTML)
        self.assertEqual(len(outputs), 2)
        self.assertIn("| 200", outputs[0])
        self.assertIn("| null", outputs[1])

    def test_build_testcases_json(self):
        cases = build_testcases("[2,7,11,15]\n9\n[3,2,4]\n6", ("json", "json"), "json", ["[0,1]", "[1,2]"])
        self.assertEqual(cases[0].args, ([2, 7, 11, 15], 9))
        self.assertEqual(cases[1].expected, [1, 2])

    def test_build_testcases_linked_list(self):
        cases = build_testcases("[2,4,3]\n[5,6,4]\n[]\n[]", ("linked_list", "linked_list"), "linked_list", ["[7,0,8]", "[]"])
        self.assertEqual(cases[0].args, ([2, 4, 3], [5, 6, 4]))
        self.assertEqual(cases[1].expected, [])

    def test_build_testcases_tables_one_object_per_example(self):
        text = '{"headers":{"E":["id","salary"]},"rows":{"E":[[1,100],[2,200]]}}\n{"headers":{"E":["id","salary"]},"rows":{"E":[[1,100]]}}'
        cases = build_testcases(text, ("tables",), "table", ["| SecondHighestSalary |\n| 200 |", "| SecondHighestSalary |\n| null |"])
        self.assertEqual(cases[0].args, ({"headers": {"E": ["id", "salary"]}, "rows": {"E": [[1, 100], [2, 200]]}},))
        self.assertEqual(cases[1].expected, [{"SecondHighestSalary": None}])

    def test_design_output_without_colon(self):
        html = '<strong>Output</strong>\n[null, &quot;kimchi&quot;]\n\n<strong>Explanation</strong>\nx'
        self.assertEqual(parse_outputs(html), ['[null, "kimchi"]'])

    def test_build_testcases_operations_two_lines_per_example(self):
        text = '["LRUCache","get"]\n[[2],[1]]\n["LRUCache","get"]\n[[1],[2]]'
        cases = build_testcases(text, ("operations",), "json", ["[null,-1]", "[null,-1]"])
        self.assertEqual(cases[0].args, (["LRUCache", "get"], [[2], [1]]))
        self.assertEqual(cases[1].expected, [None, -1])

    def test_build_testcases_rejects_count_mismatch(self):
        with self.assertRaises(LeetCodeError):
            build_testcases("[2,7,11,15]\n9", ("json", "json"), "json", ["[0,1]", "[1,2]"])

    def test_tolerance_from_statement(self):
        self.assertEqual(parse_tolerance("<p>within 10<sup>-5</sup></p>"), 1e-5)
        self.assertIsNone(parse_tolerance(TWO_SUM_HTML))


if __name__ == "__main__":
    unittest.main()

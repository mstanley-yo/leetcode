import ast
import unittest

from leetcode.problem import Problem
from leetcode.render import render_problem
from leetcode.test_case import TestCase


def make_problem(stub: str) -> Problem:
    return Problem(
        number=1,
        title="Two Sum",
        slug="two-sum",
        statement_html="<p>Given <code>nums</code>.</p>",
        method_name="twoSum",
        python_stub=stub,
        testcases=(TestCase(args=([2, 7], 9), expected=[0, 1]),),
        any_order=True,
        tolerance=None,
    )


class RenderTest(unittest.TestCase):
    def test_round_trips_testcases_and_is_valid_python(self):
        text = render_problem(make_problem("class Solution:\n    def twoSum(self, nums, target):\n        "))
        tree = ast.parse(text)
        constants = {
            n.targets[0].id: ast.literal_eval(n.value)
            for n in tree.body
            if isinstance(n, ast.Assign)
        }
        self.assertEqual(constants["TESTCASES"], [(([2, 7], 9), [0, 1])])
        self.assertEqual(constants["METHOD"], "twoSum")
        self.assertTrue(constants["ANY_ORDER"])

    def test_stub_ending_in_colon_gets_a_body(self):
        text = render_problem(make_problem("class Solution:\n    def f(self):"))
        ast.parse(text)  # would raise SyntaxError without the appended pass


if __name__ == "__main__":
    unittest.main()

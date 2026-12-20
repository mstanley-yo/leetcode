import ast
import unittest

from leetcode.problem import Problem
from leetcode.render import render_problem
from leetcode.test_case import TestCase


def make_problem(stub: str, **overrides) -> Problem:
    base = dict(
        number=1,
        title="Two Sum",
        slug="two-sum",
        statement_html="<p>Given <code>nums</code>.</p>",
        method_name="twoSum",
        python_stub=stub,
        testcases=(TestCase(args=([2, 7], 9), expected=[0, 1]),),
        any_order=True,
        tolerance=None,
        param_kinds=("json", "json"),
        return_kind="json",
        table_setup=(),
    )
    base.update(overrides)
    return Problem(**base)


def constants(text: str) -> dict:
    return {
        n.targets[0].id: ast.literal_eval(n.value)
        for n in ast.parse(text).body
        if isinstance(n, ast.Assign)
    }


class RenderTest(unittest.TestCase):
    def test_round_trips_constants(self):
        text = render_problem(make_problem("class Solution:\n    def twoSum(self, nums, target):\n        "))
        c = constants(text)
        self.assertEqual(c["TESTCASES"], [(([2, 7], 9), [0, 1])])
        self.assertEqual(c["METHOD"], "twoSum")
        self.assertEqual(c["PARAM_KINDS"], ("json", "json"))
        self.assertTrue(c["ANY_ORDER"])

    def test_stub_ending_in_colon_gets_a_body(self):
        ast.parse(render_problem(make_problem("class Solution:\n    def f(self):")))

    def test_class_mode_constants(self):
        text = render_problem(make_problem(
            "class LRU:\n    pass\nclass Solution:\n    pass",
            param_kinds=("operations",), return_kind="json",
            call_mode="class", class_name="LRU",
        ))
        c = constants(text)
        self.assertEqual((c["CALL_MODE"], c["CLASS_NAME"]), ("class", "LRU"))

    def test_tree_problem_defines_treenode(self):
        text = render_problem(make_problem(
            "class Solution:\n    def f(self, root: TreeNode | None) -> list[int]:\n        ",
            param_kinds=("tree",), return_kind="json",
        ))
        names = [n.name for n in ast.parse(text).body if isinstance(n, ast.ClassDef)]
        self.assertEqual(names, ["TreeNode", "Solution"])

    def test_linked_list_problem_defines_listnode_before_solution(self):
        text = render_problem(make_problem(
            "class Solution:\n    def addTwoNumbers(self, l1: ListNode | None, l2: ListNode | None) -> ListNode | None:\n        ",
            param_kinds=("linked_list", "linked_list"),
            return_kind="linked_list",
        ))
        tree = ast.parse(text)
        names = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
        self.assertEqual(names, ["ListNode", "Solution"])


if __name__ == "__main__":
    unittest.main()

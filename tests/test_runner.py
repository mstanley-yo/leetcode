import tempfile
import unittest
from pathlib import Path

from leetcode.loaded_solution import LoadedSolution
from leetcode.runner import Runner
from leetcode.test_case import TestCase

ADD = """
class Solution:
    def add(self, a, b):
        print("noise")  # must not break the JSON reply
        return a + b
"""
LOOP = """
class Solution:
    def add(self, a, b):
        while True:
            pass
"""
FLOAT = """
class Solution:
    def add(self, a, b):
        return a + b + 0.000001
"""
ORDER = """
class Solution:
    def add(self, a, b):
        return [1, 0]
"""
LIST_ADD = '''
class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next

class Solution:
    def add(self, l1, l2):
        # returns the first list unchanged, to exercise build + to_values
        return l1
'''


def _solution(path, cases, **kw):
    base = dict(
        method_name="add",
        any_order=False,
        tolerance=None,
        param_kinds=("json", "json"),
        return_kind="json",
        table_setup=(),
    )
    base.update(kw)
    return LoadedSolution(
        path=path,
        testcases=tuple(TestCase(args=a, expected=e) for a, e in cases),
        **base,
    )


class RunnerTest(unittest.TestCase):
    def run_source(self, source, cases, **kw):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sol.py"
            path.write_text(source)
            return Runner().run(_solution(path, cases, **kw))

    def test_pass_and_fail(self):
        results = self.run_source(ADD, [((1, 2), 3), ((1, 2), 4)])
        self.assertEqual([r.passed for r in results], [True, False])
        self.assertEqual(results[1].actual, 3)

    def test_infinite_loop_is_a_timeout_not_a_hang(self):
        results = self.run_source(LOOP, [((1, 2), 3)])
        self.assertEqual(results[0].error, "timeout")

    def test_any_order_accepts_permutation(self):
        results = self.run_source(ORDER, [((0, 0), [0, 1])], any_order=True)
        self.assertTrue(results[0].passed)

    def test_tolerance_accepts_close_float(self):
        results = self.run_source(FLOAT, [((1, 2), 3.0)], tolerance=1e-5)
        self.assertTrue(results[0].passed)

    def test_linked_list_inputs_and_outputs(self):
        results = self.run_source(
            LIST_ADD,
            [(([2, 4, 3], [5, 6, 4]), [2, 4, 3]), (([], []), [])],
            param_kinds=("linked_list", "linked_list"),
            return_kind="linked_list",
        )
        self.assertEqual([r.passed for r in results], [True, True])


class DesignAndTreeTest(unittest.TestCase):
    COUNTER = """
class Counter:
    def __init__(self, start):
        self.n = start
    def add(self, k):
        self.n += k
    def get(self):
        return self.n

class Solution:
    pass
"""
    TREE = """
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

class Solution:
    def first(self, root):
        return root.val
"""

    def run_loaded(self, source, cases, **kw):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sol.py"
            path.write_text(source)
            solution = LoadedSolution(
                path=path,
                method_name=kw.pop("method_name", "first"),
                testcases=tuple(TestCase(args=a, expected=e) for a, e in cases),
                any_order=False,
                tolerance=None,
                param_kinds=kw.pop("param_kinds", ("json",)),
                return_kind=kw.pop("return_kind", "json"),
                table_setup=(),
                call_mode=kw.pop("call_mode", "function"),
                class_name=kw.pop("class_name", None),
            )
            return Runner().run(solution)

    def test_class_mode_replays_operations(self):
        results = self.run_loaded(
            self.COUNTER,
            [((["Counter", "add", "get"], [[1], [5], []]), [None, None, 6])],
            call_mode="class", class_name="Counter", param_kinds=("operations",),
        )
        self.assertTrue(results[0].passed)

    def test_tree_input_is_built(self):
        results = self.run_loaded(self.TREE, [(([1, None, 2],), 1)], param_kinds=("tree",))
        self.assertTrue(results[0].passed)


if __name__ == "__main__":
    unittest.main()

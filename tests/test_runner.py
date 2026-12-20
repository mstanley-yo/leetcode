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


if __name__ == "__main__":
    unittest.main()

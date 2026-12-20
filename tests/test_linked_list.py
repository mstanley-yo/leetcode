import unittest

from leetcode.linked_list import LIST_NODE_SOURCE, build, to_values


class Node:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


class LinkedListTest(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(to_values(build([2, 4, 3], Node)), [2, 4, 3])

    def test_empty_is_none(self):
        self.assertIsNone(build([], Node))
        self.assertEqual(to_values(None), [])

    def test_source_defines_listnode(self):
        ns: dict = {}
        exec(LIST_NODE_SOURCE, ns)
        self.assertEqual(to_values(build([1, 2], ns["ListNode"])), [1, 2])


if __name__ == "__main__":
    unittest.main()

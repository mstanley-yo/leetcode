import unittest

from leetcode.tree import TREE_NODE_SOURCE, build_tree, to_levels


class Node:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


class TreeTest(unittest.TestCase):
    def test_round_trip(self):
        for levels in ([1, None, 2, 3], [1, 2, 3, 4, 5, None, 8, None, None, 6, 7, 9], [1]):
            with self.subTest(levels=levels):
                self.assertEqual(to_levels(build_tree(levels, Node)), levels)

    def test_shape(self):
        root = build_tree([1, None, 2, 3], Node)
        self.assertIsNone(root.left)
        self.assertEqual(root.right.val, 2)
        self.assertEqual(root.right.left.val, 3)

    def test_empty(self):
        self.assertIsNone(build_tree([], Node))
        self.assertEqual(to_levels(None), [])

    def test_trailing_nulls_trimmed(self):
        self.assertEqual(to_levels(build_tree([1, 2, None], Node)), [1, 2])

    def test_source_defines_treenode(self):
        ns: dict = {}
        exec(TREE_NODE_SOURCE, ns)
        self.assertEqual(to_levels(build_tree([3, 9, 20], ns["TreeNode"])), [3, 9, 20])


if __name__ == "__main__":
    unittest.main()

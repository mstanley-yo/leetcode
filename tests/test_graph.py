import unittest

from leetcode.graph import GRAPH_NODE_SOURCE, build_graph, to_adjacency


class Node:
    def __init__(self, val=0, neighbors=None):
        self.val = val
        self.neighbors = neighbors if neighbors is not None else []


class GraphTest(unittest.TestCase):
    def test_round_trip(self):
        for adj in ([[2, 4], [1, 3], [2, 4], [1, 3]], [[]], [[2], [1]]):
            with self.subTest(adj=adj):
                self.assertEqual(to_adjacency(build_graph(adj, Node)), adj)

    def test_empty_graph(self):
        self.assertIsNone(build_graph([], Node))
        self.assertEqual(to_adjacency(None), [])

    def test_only_reachable_nodes_are_counted(self):
        a = Node(1)
        b = Node(2)
        a.neighbors = [b]
        self.assertEqual(to_adjacency(a), [[2], []])

    def test_source_defines_node(self):
        ns: dict = {}
        exec(GRAPH_NODE_SOURCE, ns)
        self.assertEqual(to_adjacency(build_graph([[2], [1]], ns["Node"])), [[2], [1]])


if __name__ == "__main__":
    unittest.main()

from collections import deque

# The clone-graph stub puts its Node class inside a string literal, so generated files must define it.
GRAPH_NODE_SOURCE = '''class Node:
    def __init__(self, val=0, neighbors=None):
        self.val = val
        self.neighbors = neighbors if neighbors is not None else []
'''


def build_graph(adjacency: list[list[int]], node_cls: type):
    """Adjacency list -> graph. Node i (1-based) gets val i. Empty list -> None."""
    if not adjacency:
        return None
    nodes = [node_cls(i + 1) for i in range(len(adjacency))]
    for i, neighbours in enumerate(adjacency):
        nodes[i].neighbors = [nodes[j - 1] for j in neighbours]
    return nodes[0]


def to_adjacency(start) -> list[list[int]]:
    """Graph reachable from start -> adjacency list ordered by val. None -> []. Duck-typed on val/neighbors."""
    if start is None:
        return []
    seen = {start.val: start}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for other in node.neighbors:
            if other.val not in seen:
                seen[other.val] = other
                queue.append(other)
    return [[n.val for n in seen[val].neighbors] for val in sorted(seen)]

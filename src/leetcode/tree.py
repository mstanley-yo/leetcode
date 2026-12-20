from collections import deque

# Class text for generated files: the website provides TreeNode, so the file must too.
TREE_NODE_SOURCE = '''class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right
'''


def build_tree(levels: list, node_cls: type):
    """LeetCode level-order list (null = missing child) -> node tree. Empty list -> None."""
    if not levels or levels[0] is None:
        return None
    root = node_cls(levels[0])
    queue = deque([root])
    i = 1
    while queue and i < len(levels):
        node = queue.popleft()
        if levels[i] is not None:
            node.left = node_cls(levels[i])
            queue.append(node.left)
        i += 1
        if i < len(levels) and levels[i] is not None:
            node.right = node_cls(levels[i])
            queue.append(node.right)
        i += 1
    return root


def to_levels(root) -> list:
    """Node tree -> LeetCode level-order list, trailing nulls trimmed. Duck-typed on val/left/right."""
    if root is None:
        return []
    out: list = []
    queue = deque([root])
    while queue:
        node = queue.popleft()
        if node is None:
            out.append(None)
            continue
        out.append(node.val)
        queue.append(node.left)
        queue.append(node.right)
    while out and out[-1] is None:
        out.pop()
    return out

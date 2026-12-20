# Only the class text goes into generated files: the website provides ListNode, so the file must too.
LIST_NODE_SOURCE = '''class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next
'''


def build(values: list, node_cls: type):
    """Python list -> linked list of node_cls. Empty list -> None."""
    dummy = node_cls()
    curr = dummy
    for val in values:
        curr.next = node_cls(val)
        curr = curr.next
    return dummy.next


def to_values(head) -> list:
    """Linked list -> Python list. Duck-typed, so it works on any node class with val/next."""
    values = []
    while head is not None:
        values.append(head.val)
        head = head.next
    return values

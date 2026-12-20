import unittest

from leetcode.operations import replay


class Counter:
    def __init__(self, start):
        self.n = start

    def add(self, k):
        self.n += k

    def get(self):
        return self.n


class OperationsTest(unittest.TestCase):
    def test_constructor_and_void_methods_give_none(self):
        out = replay(Counter, ["Counter", "add", "get"], [[1], [5], []])
        self.assertEqual(out, [None, None, 6])

    def test_fresh_instance_per_call_sequence(self):
        self.assertEqual(replay(Counter, ["Counter", "get"], [[3], []]), [None, 3])
        self.assertEqual(replay(Counter, ["Counter", "get"], [[7], []]), [None, 7])


if __name__ == "__main__":
    unittest.main()

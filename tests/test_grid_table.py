import unittest

from leetcode.errors import LeetCodeError
from leetcode.grid_table import parse_grid

BIG_COUNTRIES = """
+-------------+------------+---------+
| name        | population | area    |
+-------------+------------+---------+
| Afghanistan | 25500100   | 652230  |
| Algeria     | 37100000   | 2381741 |
+-------------+------------+---------+
"""


class GridTableTest(unittest.TestCase):
    def test_parses_rows_with_types(self):
        rows = parse_grid(BIG_COUNTRIES)
        self.assertEqual(rows[0], {"name": "Afghanistan", "population": 25500100, "area": 652230})
        self.assertEqual(len(rows), 2)

    def test_null_and_floats(self):
        rows = parse_grid("+---+---+\n| a | b |\n+---+---+\n| null | 2.5 |\n+---+---+")
        self.assertEqual(rows, [{"a": None, "b": 2.5}])

    def test_null_is_case_insensitive(self):
        rows = parse_grid("+---+---+\n| a | b |\n+---+---+\n| Null | null |\n+---+---+")
        self.assertEqual(rows, [{"a": None, "b": None}])

    def test_header_only_is_empty(self):
        self.assertEqual(parse_grid("+---+\n| a |\n+---+"), [])

    def test_ragged_row_raises(self):
        with self.assertRaises(LeetCodeError):
            parse_grid("+---+\n| a | b |\n+---+\n| 1 |\n+---+")


if __name__ == "__main__":
    unittest.main()

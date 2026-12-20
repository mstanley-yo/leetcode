import unittest

try:
    import pandas as pd

    from leetcode.pandas_convert import build_tables, canonical, setup_frames
except ImportError:  # pandas is an optional extra
    pd = None


@unittest.skipIf(pd is None, "pandas not installed (pip install -e '.[pandas]')")
class PandasConvertTest(unittest.TestCase):
    SETUP = [
        "Person = pd.DataFrame([], columns=['personId', 'lastName']).astype({'personId':'Int64', 'lastName':'object'})"
    ]

    def test_build_tables_uses_setup_dtypes(self):
        frames = setup_frames(self.SETUP)
        value = {"headers": {"Person": ["personId", "lastName"]}, "rows": {"Person": [[1, "Wang"]]}}
        (df,) = build_tables(value, frames)
        self.assertEqual(str(df["personId"].dtype), "Int64")
        self.assertEqual(df.iloc[0]["lastName"], "Wang")

    def test_canonical_plain_values(self):
        df = pd.DataFrame({"a": pd.array([1, None], dtype="Int64"), "b": [1.5, float("nan")]})
        self.assertEqual(canonical(df), [{"a": 1, "b": 1.5}, {"a": None, "b": None}])


if __name__ == "__main__":
    unittest.main()

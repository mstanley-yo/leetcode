"""pandas side of table problems. Only module that imports pandas; the worker loads it on demand."""

import math
import re

import pandas as pd

_NAME_RE = re.compile(r"^\s*(\w+)\s*=")


def setup_frames(statements: list[str]) -> list[tuple[str, pd.DataFrame]]:
    """Run the pythondata statements; each gives an empty frame whose dtypes we copy to inputs."""
    ns: dict = {"pd": pd}
    frames = []
    for stmt in statements:
        exec(stmt, ns)
        name = _NAME_RE.match(stmt).group(1)
        frames.append((name, ns[name]))
    return frames


def build_tables(case_value: dict, frames: list[tuple[str, pd.DataFrame]]) -> list[pd.DataFrame]:
    """One example's {"headers": {...}, "rows": {...}} -> DataFrames, in setup order."""
    tables = []
    for name, empty in frames:
        spec = case_value["rows"][name]
        headers = case_value["headers"][name]
        tables.append(pd.DataFrame(spec, columns=headers).astype(empty.dtypes.to_dict()))
    return tables


def canonical(df: pd.DataFrame) -> list[dict]:
    """DataFrame -> row dicts of plain Python values, comparable with parse_grid output."""
    return [{k: _plain(v) for k, v in row.items()} for row in df.to_dict("records")]


def _plain(value):
    if pd.api.types.is_scalar(value) and pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")
    if hasattr(value, "item"):  # numpy scalar
        return value.item()
    return value

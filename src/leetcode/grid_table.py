import re
from typing import Any

from leetcode.errors import LeetCodeError

_INT_RE = re.compile(r"-?\d+")
_FLOAT_RE = re.compile(r"-?\d+\.\d+")


def _coerce(cell: str) -> Any:
    # SQL NULL is written "null" in some statements and "Null" in others. A literal string "null" is misread (known ceiling).
    if cell.lower() == "null":
        return None
    if _INT_RE.fullmatch(cell):
        return int(cell)
    if _FLOAT_RE.fullmatch(cell):
        return float(cell)
    return cell


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_grid(text: str) -> list[dict]:
    """Parse LeetCode's ASCII grid table (+---+ borders) into row dicts keyed by column name."""
    rows = [line.strip() for line in text.splitlines() if line.strip().startswith("|")]
    if not rows:
        raise LeetCodeError("expected a grid table in the Output block")
    header = _cells(rows[0])
    result = []
    for line in rows[1:]:
        cells = _cells(line)
        if len(cells) != len(header):
            raise LeetCodeError(f"grid row has {len(cells)} cells, header has {len(header)}: {line}")
        result.append({h: _coerce(c) for h, c in zip(header, cells)})
    return result

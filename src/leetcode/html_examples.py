import html
import json
import re

from leetcode.errors import LeetCodeError
from leetcode.grid_table import parse_grid
from leetcode.test_case import TestCase

# Output text ends at </pre>, </p>, or the next <strong> ("Explanation:" can share a <pre> block).
_OUTPUT_RE = re.compile(r"<strong>Output:?</strong>(.*?)(?:</pre>|</p>|<strong>)", re.S)  # design problems omit the colon
_TAG_RE = re.compile(r"<[^>]+>")
_TOLERANCE_RE = re.compile(r"within 10\^?-(\d+)")


# Kinds that take more than one line per example; every other kind takes one.
LINES_PER_KIND = {"operations": 2}


def _text(fragment: str) -> str:
    return html.unescape(_TAG_RE.sub("", fragment)).strip()


def parse_outputs(statement_html: str) -> list[str]:
    """Return the text of each example's 'Output:' block, in statement order."""
    return [_text(m) for m in _OUTPUT_RE.findall(statement_html)]


def parse_tolerance(statement_html: str) -> float | None:
    """Return 10**-N if the statement says 'within 10^-N', else None."""
    m = _TOLERANCE_RE.search(_text(statement_html))
    return 10 ** -int(m.group(1)) if m else None


def build_testcases(
    example_testcases: str,
    param_kinds: tuple[str, ...],
    return_kind: str,
    outputs: list[str],
) -> tuple[TestCase, ...]:
    """Pair exampleTestcases with expected outputs, decoding each by kind.

    One line per example. For "tables" the line is one JSON object (all tables); otherwise it has one
    JSON value per parameter, one line each.
    """
    lines = [line for line in example_testcases.splitlines() if line.strip()]
    per_example = sum(LINES_PER_KIND.get(kind, 1) for kind in param_kinds)
    if per_example == 0 or len(lines) % per_example:
        raise LeetCodeError("exampleTestcases does not match the parameter count")
    inputs = []
    try:
        for i in range(0, len(lines), per_example):
            inputs.append(tuple(json.loads(line) for line in lines[i : i + per_example]))
    except ValueError as e:
        raise LeetCodeError(f"cannot decode example input: {e}") from e
    if len(inputs) != len(outputs):
        raise LeetCodeError(f"found {len(inputs)} example inputs but {len(outputs)} Output blocks")

    cases = []
    for args, out in zip(inputs, outputs):
        try:
            expected = parse_grid(out) if return_kind == "table" else json.loads(out)
        except ValueError as e:
            raise LeetCodeError(f"cannot decode expected output {out!r}: {e}") from e
        cases.append(TestCase(args=args, expected=expected))
    return tuple(cases)

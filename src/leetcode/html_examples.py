import html
import json
import re

from leetcode.errors import LeetCodeError
from leetcode.test_case import TestCase

_OUTPUT_RE = re.compile(r"<strong>Output:</strong>(.*?)(?:</p>|</pre>|\n|<strong>)", re.S)
_TAG_RE = re.compile(r"<[^>]+>")
_TOLERANCE_RE = re.compile(r"within 10\^?-(\d+)")


def _text(fragment: str) -> str:
    return html.unescape(_TAG_RE.sub("", fragment)).strip()


def parse_outputs(statement_html: str) -> list[str]:
    """Return the raw 'Output:' values of each example, in statement order."""
    return [_text(m) for m in _OUTPUT_RE.findall(statement_html)]


def parse_tolerance(statement_html: str) -> float | None:
    """Return 10**-N if the statement says 'within 10^-N', else None."""
    m = _TOLERANCE_RE.search(_text(statement_html))
    return 10 ** -int(m.group(1)) if m else None


def build_testcases(
    example_testcases: str, param_count: int, outputs: list[str]
) -> tuple[TestCase, ...]:
    """Pair LeetCode's exampleTestcases (one JSON value per param per example) with expected outputs."""
    lines = [line for line in example_testcases.splitlines() if line.strip()]
    if param_count == 0 or len(lines) % param_count:
        raise LeetCodeError("exampleTestcases does not match the parameter count")
    cases = []
    for i in range(0, len(lines), param_count):
        args = tuple(json.loads(line) for line in lines[i : i + param_count])
        cases.append(args)
    if len(cases) != len(outputs):
        raise LeetCodeError(
            f"found {len(cases)} example inputs but {len(outputs)} Output: lines"
        )
    try:
        return tuple(
            TestCase(args=args, expected=json.loads(out))
            for args, out in zip(cases, outputs)
        )
    except ValueError as e:
        raise LeetCodeError(f"cannot decode expected output: {e}") from e

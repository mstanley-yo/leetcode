import html
import re

from leetcode.problem import Problem

_TAG_RE = re.compile(r"<[^>]+>")
_BLANK_RE = re.compile(r"\n{3,}")
BODY_INDENT = " " * 8


def _statement_text(statement_html: str) -> str:
    text = html.unescape(_TAG_RE.sub("", statement_html))
    return _BLANK_RE.sub("\n\n", text).strip()


def _stub(stub: str) -> str:
    stub = stub.rstrip()
    # LeetCode's stub can end with a bare 'def ...:' line, which is a SyntaxError as-is.
    return stub + f"\n{BODY_INDENT}pass" if stub.endswith(":") else stub


def render_problem(problem: Problem) -> str:
    """Render the generated solution file. Keep it importable with no side effects."""
    doc = f"{problem.number}. {problem.title}\nURL: https://leetcode.com/problems/{problem.slug}/\n\n"
    doc += _statement_text(problem.statement_html)
    doc = doc.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')

    cases = "\n".join(f"    ({tuple(c.args)!r}, {c.expected!r})," for c in problem.testcases)
    return "\n".join(
        [
            "from typing import *",
            "",
            f'"""\n{doc}\n"""',
            "",
            _stub(problem.python_stub),
            "",
            f"METHOD = {problem.method_name!r}",
            f"ANY_ORDER = {problem.any_order!r}",
            f"TOLERANCE = {problem.tolerance!r}",
            "TESTCASES = [",
            cases,
            "]",
            "",
        ]
    )

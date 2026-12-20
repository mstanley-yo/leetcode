import html
import re

from leetcode.linked_list import LIST_NODE_SOURCE
from leetcode.graph import GRAPH_NODE_SOURCE
from leetcode.tree import TREE_NODE_SOURCE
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
    """Render the generated solution file. Importable with no side effects."""
    doc = f"{problem.number}. {problem.title}\nURL: https://leetcode.com/problems/{problem.slug}/\n\n"
    doc += _statement_text(problem.statement_html)
    doc = doc.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')

    cases = "\n".join(f"    ({tuple(c.args)!r}, {c.expected!r})," for c in problem.testcases)
    parts = ["from typing import *", "", f'"""\n{doc}\n"""', ""]
    if "linked_list" in problem.param_kinds or problem.return_kind == "linked_list":
        parts += [LIST_NODE_SOURCE]
    if "tree" in problem.param_kinds or problem.return_kind == "tree":
        parts += [TREE_NODE_SOURCE]
    if "graph" in problem.param_kinds or problem.return_kind == "graph":
        parts += [GRAPH_NODE_SOURCE]
    parts += [
        _stub(problem.python_stub),
        "",
        f"METHOD = {problem.method_name!r}",
        f"PARAM_KINDS = {problem.param_kinds!r}",
        f"RETURN_KIND = {problem.return_kind!r}",
        f"TABLE_SETUP = {list(problem.table_setup)!r}",
        f"CALL_MODE = {problem.call_mode!r}",
        f"CLASS_NAME = {problem.class_name!r}",
        f"ANY_ORDER = {problem.any_order!r}",
        f"TOLERANCE = {problem.tolerance!r}",
        "TESTCASES = [",
        cases,
        "]",
        "",
    ]
    return "\n".join(parts)

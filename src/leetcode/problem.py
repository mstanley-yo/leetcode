from dataclasses import dataclass

from leetcode.test_case import TestCase


@dataclass(frozen=True)
class Problem:
    number: int
    title: str
    slug: str
    statement_html: str
    method_name: str
    python_stub: str
    testcases: tuple[TestCase, ...]
    any_order: bool
    tolerance: float | None
    param_kinds: tuple[str, ...]  # "json" | "linked_list" | "tables"
    return_kind: str  # "json" | "linked_list" | "table"
    table_setup: tuple[str, ...]  # pythondata statements, empty unless table problem
    call_mode: str = "function"  # "function" | "class" (design problems)
    class_name: str | None = None  # the design class, for call_mode "class"

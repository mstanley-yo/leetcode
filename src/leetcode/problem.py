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

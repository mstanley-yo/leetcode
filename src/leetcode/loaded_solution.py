from dataclasses import dataclass
from pathlib import Path

from leetcode.test_case import TestCase


@dataclass(frozen=True)
class LoadedSolution:
    path: Path
    method_name: str
    testcases: tuple[TestCase, ...]
    any_order: bool
    tolerance: float | None
    param_kinds: tuple[str, ...]
    return_kind: str
    table_setup: tuple[str, ...]
    call_mode: str = "function"
    class_name: str | None = None

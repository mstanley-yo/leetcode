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

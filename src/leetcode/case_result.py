from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CaseResult:
    index: int
    passed: bool
    actual: Any
    expected: Any
    error: str | None

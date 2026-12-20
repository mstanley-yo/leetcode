from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TestCase:
    args: tuple
    expected: Any

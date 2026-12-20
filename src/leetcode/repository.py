import os
import tempfile
from pathlib import Path

from leetcode.problem import Problem

PROBLEMS_DIR = Path(__file__).resolve().parent / "problems"


class ProblemRepository:
    """Where generated solution files live, and how they are named."""

    def __init__(self, directory: Path = PROBLEMS_DIR):
        self.directory = directory

    def file_name(self, problem: Problem) -> str:
        return f"q{problem.number}_{problem.slug.replace('-', '_')}.py"

    def find(self, number: int) -> Path | None:
        matches = sorted(self.directory.glob(f"q{number}_*.py"))
        return matches[0] if matches else None

    def write(self, problem: Problem, text: str) -> Path:
        """Write atomically: a failed write never leaves a half-written file."""
        self.directory.mkdir(parents=True, exist_ok=True)
        target = self.directory / self.file_name(problem)
        fd, tmp = tempfile.mkstemp(dir=self.directory, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, target)
        return target

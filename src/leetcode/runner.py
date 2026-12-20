import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

from leetcode.case_result import CaseResult
from leetcode.loaded_solution import LoadedSolution

TIMEOUT_SECONDS = 5
WORKER = Path(__file__).resolve().with_name("_worker.py")


class Runner:
    """Runs a solution in an isolated child process and compares results."""

    def run(self, solution: LoadedSolution) -> list[CaseResult]:
        cases = solution.testcases
        payload = {
            "path": str(solution.path),
            "method": solution.method_name,
            "cases": [list(c.args) for c in cases],
            "param_kinds": list(solution.param_kinds),
            "return_kind": solution.return_kind,
            "table_setup": list(solution.table_setup),
            "call_mode": solution.call_mode,
            "class_name": solution.class_name,
        }
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(WORKER)],
                input=json.dumps(payload),
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return [self._error(i, c, "timeout") for i, c in enumerate(cases)]

        try:
            reply = json.loads(proc.stdout)
        except ValueError:
            tail = proc.stderr.strip().splitlines()[-1:] or [f"exit {proc.returncode}"]
            return [self._error(i, c, tail[0]) for i, c in enumerate(cases)]
        if "fatal" in reply:
            return [self._error(i, c, reply["fatal"]) for i, c in enumerate(cases)]

        by_index = {r["index"]: r for r in reply["results"]}
        results = []
        for i, case in enumerate(cases):
            r = by_index[i]
            if "error" in r:
                results.append(self._error(i, case, r["error"]))
                continue
            passed = _same(r["actual"], case.expected, solution.any_order, solution.tolerance)
            results.append(
                CaseResult(i, passed, r["actual"], case.expected, None)
            )
        return results

    @staticmethod
    def _error(index: int, case, message: str) -> CaseResult:
        return CaseResult(index, False, None, case.expected, message)


def _same(actual: Any, expected: Any, any_order: bool, tolerance: float | None) -> bool:
    if isinstance(actual, list) and isinstance(expected, list):
        if len(actual) != len(expected):
            return False
        if any_order:
            remaining = list(expected)
            for a in actual:
                match = next((e for e in remaining if _same(a, e, False, tolerance)), None)
                if match is None:
                    return False
                remaining.remove(match)
            return True
        return all(_same(a, e, False, tolerance) for a, e in zip(actual, expected))
    numeric = (int, float)
    if (
        tolerance is not None
        and isinstance(actual, numeric) and isinstance(expected, numeric)
        and not isinstance(actual, bool) and not isinstance(expected, bool)
    ):
        return math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance)
    return actual == expected

import argparse
import sys
from pathlib import Path

from leetcode.client import LeetCodeClient
from leetcode.errors import LeetCodeError
from leetcode.render import render_problem
from leetcode.repository import ProblemRepository
from leetcode.runner import Runner
from leetcode.settings import Settings
from leetcode.solution_file import SolutionFile


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lc", description="Fetch and check LeetCode solutions")
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="fetch a problem into the problems directory")
    fetch.add_argument("number", type=int, help="LeetCode problem number")

    check = sub.add_parser("check", help="run the example cases of a problem")
    check.add_argument("target", help="problem number, or path to a generated .py file")

    args = parser.parse_args(argv)
    try:
        if args.command == "fetch":
            if args.number < 1:
                parser.error("problem number must be >= 1")
            return _fetch(args.number)
        return _check(args.target)
    except LeetCodeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


def _repository() -> ProblemRepository:
    return ProblemRepository(Settings.load().problems_dir)


def _fetch(number: int) -> int:
    repo = _repository()
    if existing := repo.find(number):
        print(f"already exists: {existing}")
        return 0

    client = LeetCodeClient()
    problem = client.get_question(client.resolve_slug(number))
    path = repo.write(problem, render_problem(problem))
    print(f"wrote {path}")
    return 0


def _check(target: str) -> int:
    if target.isdigit():
        path = _repository().find(int(target))
        if path is None:
            raise LeetCodeError(f"no file for problem {target}; run `lc fetch {target}` first")
    else:
        path = Path(target)
        if not path.is_file():
            raise LeetCodeError(f"no such file: {target}")

    solution = SolutionFile().load(path)
    results = Runner().run(solution)
    for r in results:
        n = r.index + 1
        if r.error is not None:
            print(f"case {n}: ERROR {r.error}")
        elif r.passed:
            print(f"case {n}: PASS")
        else:
            print(f"case {n}: FAIL expected {r.expected!r} got {r.actual!r}")

    passed = sum(r.passed for r in results)
    print(f"{passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1

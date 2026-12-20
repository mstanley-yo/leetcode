import ast
from pathlib import Path

from leetcode.errors import LeetCodeError
from leetcode.loaded_solution import LoadedSolution
from leetcode.test_case import TestCase

REQUIRED = (
    "METHOD",
    "PARAM_KINDS",
    "RETURN_KIND",
    "TABLE_SETUP",
    "ANY_ORDER",
    "TOLERANCE",
    "TESTCASES",
)
# Added after the first release; older generated files lack them and mean a plain function.
OPTIONAL = {"CALL_MODE": "function", "CLASS_NAME": None}


class SolutionFile:
    """Reads a generated file's constants with ast, without importing user code."""

    def load(self, path: Path) -> LoadedSolution:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as e:
            raise LeetCodeError(f"{path.name}: syntax error at line {e.lineno}") from e

        values: dict = {}
        for node in tree.body:
            if (
                isinstance(node, ast.Assign)
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in REQUIRED + tuple(OPTIONAL)
            ):
                values[node.targets[0].id] = ast.literal_eval(node.value)

        missing = [name for name in REQUIRED if name not in values]
        if missing:
            raise LeetCodeError(f"{path.name}: missing {', '.join(missing)}")

        return LoadedSolution(
            path=path.resolve(),
            method_name=values["METHOD"],
            testcases=tuple(
                TestCase(args=tuple(args), expected=expected)
                for args, expected in values["TESTCASES"]
            ),
            any_order=values["ANY_ORDER"],
            tolerance=values["TOLERANCE"],
            param_kinds=tuple(values["PARAM_KINDS"]),
            return_kind=values["RETURN_KIND"],
            table_setup=tuple(values["TABLE_SETUP"]),
            call_mode=values.get("CALL_MODE", OPTIONAL["CALL_MODE"]),
            class_name=values.get("CLASS_NAME", OPTIONAL["CLASS_NAME"]),
        )

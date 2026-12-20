"""Child process: run one generated solution against its cases.

Launched by file path with `python -I`, so it adds the package's parent directory to sys.path itself.
Reads JSON on stdin, writes one JSON object on the real stdout. pandas is imported only for table problems.
"""

import importlib.util
import json
import sys
from pathlib import Path


def main() -> None:
    sys.dont_write_bytecode = True  # keep __pycache__ out of ~/leetcode/problems
    payload = json.load(sys.stdin)
    reply = sys.stdout
    sys.stdout = sys.stderr  # user print() goes to stderr, not into the reply
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

    from leetcode.linked_list import build, to_values

    try:
        spec = importlib.util.spec_from_file_location("solution", payload["path"])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        owner = getattr(module, "Solution", None)  # pandas stubs are a bare top-level function
        getattr(owner or module, payload["method"])  # fail early if the method is missing
        frames = None
        if "tables" in payload["param_kinds"]:
            from leetcode.pandas_convert import setup_frames

            frames = setup_frames(payload["table_setup"])
    except ModuleNotFoundError as e:
        hint = " (install the extra: pip install -e '.[pandas]')" if "pandas" in str(e) else ""
        print(json.dumps({"fatal": f"{e}{hint}"}), file=reply)
        return
    except Exception as e:
        print(json.dumps({"fatal": f"{type(e).__name__}: {e}"}), file=reply)
        return

    def convert_args(args: list) -> list:
        out = []
        for value, kind in zip(args, payload["param_kinds"]):
            if kind == "linked_list":
                out.append(build(value, module.ListNode))
            elif kind == "tables":
                from leetcode.pandas_convert import build_tables

                out.extend(build_tables(value, frames))
            else:
                out.append(value)
        return out

    def convert_return(value):
        if payload["return_kind"] == "linked_list":
            return to_values(value)
        if payload["return_kind"] == "table":
            from leetcode.pandas_convert import canonical

            return canonical(value)
        return value

    results = []
    for index, args in enumerate(payload["cases"]):
        try:
            # Fresh instance per case, as on the website.
            fn = getattr(owner(), payload["method"]) if owner else getattr(module, payload["method"])
            actual = fn(*convert_args(args))
            results.append({"index": index, "actual": convert_return(actual)})
        except Exception as e:
            results.append({"index": index, "error": f"{type(e).__name__}: {e}"})
    print(json.dumps({"results": results}, default=repr), file=reply)


if __name__ == "__main__":
    main()

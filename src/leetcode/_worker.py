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

    from leetcode.graph import build_graph, to_adjacency
    from leetcode.linked_list import build, to_values
    from leetcode.operations import replay
    from leetcode.tree import build_tree, to_levels

    is_class = payload["call_mode"] == "class"
    try:
        spec = importlib.util.spec_from_file_location("solution", payload["path"])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        owner = getattr(module, "Solution", None)  # pandas stubs are a bare top-level function
        if not is_class:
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
            elif kind == "tree":
                out.append(build_tree(value, module.TreeNode))
            elif kind == "graph":
                out.append(build_graph(value, module.Node))
            elif kind == "tables":
                from leetcode.pandas_convert import build_tables

                out.extend(build_tables(value, frames))
            else:
                out.append(value)
        return out

    def convert_return(value):
        kind = payload["return_kind"]
        if kind == "linked_list":
            return to_values(value)
        if kind == "tree":
            return to_levels(value)
        if kind == "graph":
            return to_adjacency(value)
        if kind == "table":
            from leetcode.pandas_convert import canonical

            return canonical(value)
        return value

    results = []
    for index, args in enumerate(payload["cases"]):
        try:
            if is_class:
                names, arg_lists = args
                actual = replay(getattr(module, payload["class_name"]), names, arg_lists)
            else:
                # Fresh instance per case, as on the website.
                fn = getattr(owner(), payload["method"]) if owner else getattr(module, payload["method"])
                actual = convert_return(fn(*convert_args(args)))
            results.append({"index": index, "actual": actual})
        except Exception as e:
            results.append({"index": index, "error": f"{type(e).__name__}: {e}"})
    print(json.dumps({"results": results}, default=repr), file=reply)


if __name__ == "__main__":
    main()

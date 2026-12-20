"""Child process: run one generated solution against its cases. Stdlib only.

Launched by file path with `python -I`, so it must not import the leetcode package.
Reads JSON on stdin, writes one JSON object on the real stdout.
"""

import importlib.util
import json
import sys


def main() -> None:
    sys.dont_write_bytecode = True  # keep __pycache__ out of ~/leetcode/problems
    payload = json.load(sys.stdin)
    reply = sys.stdout
    sys.stdout = sys.stderr  # user print() goes to stderr, not into the reply

    try:
        spec = importlib.util.spec_from_file_location("solution", payload["path"])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        getattr(module.Solution, payload["method"])  # fail early if the method is missing
    except Exception as e:
        print(json.dumps({"fatal": f"{type(e).__name__}: {e}"}), file=reply)
        return

    results = []
    for index, args in enumerate(payload["cases"]):
        try:
            # Fresh instance per case, as on the website.
            actual = getattr(module.Solution(), payload["method"])(*args)
            results.append({"index": index, "actual": actual})
        except Exception as e:
            results.append({"index": index, "error": f"{type(e).__name__}: {e}"})
    print(json.dumps({"results": results}, default=repr), file=reply)


if __name__ == "__main__":
    main()

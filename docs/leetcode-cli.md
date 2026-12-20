Status: implemented 2026-12-20 on develop; not merged, not deployed.

# LeetCode CLI: fetch and check solutions

## Problem

Solving LeetCode problems locally means copy-pasting the stub from the website, hand-writing the examples,
and checking by pasting into the browser. The repo already has `get_leetcode.py`, which fetches a problem
into `~/Python/leetcode/<num>-<slug>.py`, but it has hard-coded absolute paths (`/Users/stanleyyo/...`), writes
into an Obsidian folder, opens files with `open`, has no way to run anything, and needs `requests` and
`html2text` which are not installed here or declared anywhere.

Reference case (verified against leetcode.com on 2026-12-20):

- `frontend_question_id` 1, `titleSlug` `two-sum`, title `Two Sum`.
- GraphQL `question.exampleTestcases` is `"[2,7,11,15]\n9\n[3,2,4]\n6\n[3,3]\n6"`: one JSON value per
  parameter, one block per example. This is what the website's Run button uses.
- GraphQL `question.metaData` gives the method name (`twoSum`), params with types (`integer[]`, `integer`),
  and the return type.
- The expected outputs are not in any structured field. They appear in the HTML `content` as
  `<strong>Output:</strong> <code>[0,1]</code>`, one per example, in the same order as `exampleTestcases`.
- The statement says "You can return the answer in any order", so `[1,0]` must also pass. Exact equality
  would be wrong here.

## Requirement

1. `lc fetch <number>`: resolve the number to a slug, fetch the problem, and write
   `~/leetcode/problems/q<number>_<title_slug_snake>.py`, e.g. `src/leetcode/problems/q1_two_sum.py`.
   If the file already exists, print its path and do not overwrite it.
2. The generated file contains: the problem statement as a module docstring, the Solution stub from the
   Python3 snippet, and a `TESTCASES` literal with the example inputs and expected outputs. It must be
   importable without side effects. No `sol = Solution(); print(...)` footer.
3. `lc check <number>` (or `lc check <path>`): read the file, run `Solution.<method>` against every entry in
   `TESTCASES`, and print one line per case plus a summary. Exit 0 only if all pass.
4. "Same as the website" means the Run button: the example cases, same argument order and same JSON
   encoding of values. Hidden judge cases (Submit) need an authenticated session and are out of scope.
5. No runtime dependencies beyond the standard library. Python 3.12 (already present).
6. Works offline for `check`: it reads only the generated file.

## Design

Responsibilities, one per module:

- **Network** (`client.py`, class `LeetCodeClient`): the only place that talks to leetcode.com. Methods:
  `resolve_slug(number) -> str` (uses `api/problems/all/`, the same endpoint `get_leetcode.py` uses) and
  `get_question(slug) -> Problem`. Uses `urllib.request` with a timeout and raises `LeetCodeError` on
  HTTP or missing-data errors. Knows the URLs and nothing about files.
- **Domain values** (`problem.py` class `Problem`, `test_case.py` class `TestCase`): frozen dataclasses. `Problem`
  holds `number`, `title`, `slug`, `statement_html`, `method_name`, `python_stub`, `testcases`,
  `any_order`, `tolerance`. `TestCase` holds `args: tuple`, `expected: Any`. No logic, no I/O.
- **Parsing of the website data** (`html_examples.py`, functions `parse_outputs(statement_html) -> list[str]`,
  `build_testcases(inputs_block, outputs) -> list[TestCase]`, `parse_tolerance(statement_html) -> float | None`):
  turns `exampleTestcases` lines into `json.loads` args and pairs them with the `Output:` values. Raises if
  the counts differ. Input decoding is one line per param, so no regex on the input text. `parse_tolerance`
  matches `within 10^-N` in the statement and returns `10**-N`, else `None`. `parse_outputs` strips tags and
  applies `html.unescape` before returning, so `&quot;abc&quot;` becomes `"abc"` for `json.loads`.
- **Rendering** (`render.py`, function `render_problem(problem) -> str`): produces the `.py` text, in this
  order: `from typing import *`, the statement as a docstring (HTML stripped with stdlib `html.parser`;
  backslashes and `"""` escaped), the Python3 stub, `METHOD`, `ANY_ORDER`, `TOLERANCE`, and `TESTCASES`
  as a literal list of `(args_tuple, expected)`, so `check` can read it with `ast.literal_eval`. If the stub's
  last non-blank line ends with `:` (LeetCode's Two Sum stub does), render appends a `pass` at 8-space indent,
  otherwise the file is a SyntaxError on import.
- **Storage** (`repository.py`, class `ProblemRepository`): knows the directory
  (`src/leetcode/problems/`, resolved relative to the package, not the cwd), builds the filename
  (`file_name(problem) -> str`), finds an existing file for a number (`find(number) -> Path | None`, glob
  `q<number>_*.py`), and writes atomically (write to a temp file in the same dir, then `os.replace`).
- **Solution loading** (`solution_file.py`, class `SolutionFile`): `load(path) -> LoadedSolution`. Uses
  `ast` to read the `TESTCASES` literal, the `class Solution` method name, and the `any_order` flag
  without importing user code. It fails with a clear message if the file does not have the expected shape.
- **Running** (`runner.py`, class `Runner`, plus `case_result.py` class `CaseResult`):
  `run(loaded: LoadedSolution) -> list[CaseResult]`. The user code is imported and executed in a child
  process: `python -I <abs path to _worker.py> <path>` (launched by file path, so `src` need not be on
  `sys.path`; `_worker.py` is stdlib-only and imports nothing from `leetcode`), with the method name, cases and flags sent as JSON on
  stdin, and a 5 s wall-clock timeout per case (a constant in `runner.py`). The worker prints one JSON
  result per case. This isolates infinite loops, recursion crashes and `print` noise from the CLI.
  Comparison: `==`; sorted-equal for lists when `any_order`; `math.isclose(rel_tol=tolerance)` for floats
  when `tolerance` is set. `CaseResult` holds `index`, `passed`, `actual`, `expected`, `error`
  (`None`, `"timeout"`, or the exception text).
- **CLI** (`cli.py`, function `main(argv) -> int`): argparse with two subcommands, `fetch` and `check`.
  It wires `LeetCodeClient`, `ProblemRepository`, `Runner` together and prints. No business logic.
  Output: one line per case, `case 1: PASS` or `case 2: FAIL expected [1,0] got [0,1]` (or the error),
  then `N/M passed`. Exit codes: 0 all passed, 1 any failure or fetch error, 2 usage error (argparse).
- `__main__.py` calls `cli.main`. `pyproject.toml` declares the `lc = "leetcode.cli:main"` console script.

Layers, top to bottom: `cli` -> (`client`, `repository`, `runner`) -> (`html_examples`, `render`,
`solution_file`) -> domain values. Nothing below imports upward.

Problems with no `python3` snippet (SQL, Pandas-only, some Shell) and design-class problems (metaData
`classname` + `methods`) fail `fetch` with a clear message and write nothing.

Failure behavior:

- `fetch` is idempotent: an existing file is never overwritten. A failed fetch writes nothing (the file is
  written only after the problem is fully parsed, and the write is atomic).
- `fetch` fails with exit 1 when `Output:` count != example count, and does not write a file. The user can
  then fix the parser or add the cases by hand.
- `check` never writes. A crashing or timing-out user solution is reported as a failed case, not a CLI crash.
- Network errors in `fetch` produce one line on stderr and exit 1.

## Decisions

All grill answers and settled defaults:

| Topic | Decision | Why |
|---|---|---|
| Filename slug | `titleSlug` with `-` replaced by `_` (`q1_two_sum.py`) | Already lowercase ASCII, unique per problem. Title "Two Sum" needs slugifying and can collide. |
| Dependencies | stdlib only (`urllib`, `json`, `html.parser`, `ast`, `argparse`) | Nothing to install; `get_leetcode.py`'s `requests`/`html2text` are not installed here. |
| Expected values source | parsed from statement `Output:` lines, stored in the file | `check` works offline; the user can edit the literal to fix a bad parse. |
| Execution | child process with timeout | Protects the CLI from hangs and bad `print`/`sys.exit` in user code. |
| Comparison | exact `==`; `any_order` flag set when the statement contains "in any order" | Two Sum-style problems would otherwise fail correct answers. The flag is in the file, so it is editable. |
| Supported param types | JSON-decodable: ints, floats, bools, strings, nested lists, null | Covers the Run behaviour for most problems. `ListNode`/`TreeNode` are rejected (see Decisions). |
| Entry point | `lc` console script after `pip install -e .`; `PYTHONPATH=src python -m leetcode` before install | `src/` layout needs either install or PYTHONPATH. |
| Existing `get_leetcode.py` | left untouched | It is the user's current workflow; the new CLI does not depend on it. |
| Git branch | work on a new local `develop` branch from `main` (8c2be70) | Git-flow rule; nothing pushed, `main` untouched. |
| Generated files in git | gitignored (`src/leetcode/problems/q*_*.py`) | User choice; the files are regenerated by `lc fetch`. |
| ListNode / TreeNode params | rejected with a clear error in v1 | User choice (defer to v2); `linkedlist.py` stays at the root, untouched. |
| Problem-list cache | none; download on each `fetch` | User choice; `fetch` is rare, a few hundred KB. |
| Float answers | tolerance parsed from `within 10^-N` in the statement, stored as `TOLERANCE` | User choice; matches the website, no-op when absent. |
| Design-class problems | rejected by `fetch` in v1 | User choice (reject in v1); the runner stays single-method. |
| Typing names in generated file | `from typing import *` at the top | LeetCode stubs use bare `List`/`Optional`; without this they raise NameError on import. |
| Empty stub body | `pass` appended when the stub ends with `:` | Snippet ends with a bare `def ...:` line, which is a SyntaxError as-is. |

## Files

One class per file, snake_case file names:

```
pyproject.toml
src/leetcode/__init__.py          (empty)
src/leetcode/__main__.py          main() entry for python -m leetcode
src/leetcode/cli.py               main(argv): argparse, fetch/check dispatch
src/leetcode/client.py            LeetCodeClient
src/leetcode/errors.py            LeetCodeError (exception only)
src/leetcode/problem.py           Problem (dataclass)
src/leetcode/test_case.py         TestCase (dataclass)
src/leetcode/case_result.py       CaseResult (dataclass)
src/leetcode/html_examples.py     parse_outputs(), build_testcases()
src/leetcode/render.py            render_problem()
src/leetcode/repository.py        ProblemRepository
src/leetcode/solution_file.py     SolutionFile
src/leetcode/loaded_solution.py   LoadedSolution (dataclass)
src/leetcode/runner.py            Runner
src/leetcode/_worker.py           child-process entry: runs one solution, prints JSON
src/leetcode/problems/            generated files (q<N>_<slug>.py)
tests/test_html_examples.py
tests/test_render.py
tests/test_solution_file.py
tests/test_runner.py
tests/test_cli.py
```

`LoadedSolution` (`loaded_solution.py`, dataclass: `path`, `method_name`, `testcases`, `any_order`) is
the return type of `SolutionFile.load` and the input of `Runner.run`, so it gets its own file.

`.gitignore`: add `src/leetcode/problems/q*_*.py` (decided in the grill, see Decisions). The old `[0-9]*-*.py` rule is kept.

## Tests

Standard library `unittest`, run as `PYTHONPATH=src python -m unittest discover -s tests` from the repo root. Each module has one check
that fails if its core logic breaks:

- `test_html_examples`: the Two Sum statement yields its `Output:` values in order (`[0,1]`, `[1,2]`, `[0,1]`
  as raw strings); `build_testcases` raises when the counts differ; the Two Sum input block decodes to
  `([2,7,11,15], 9)`; `parse_tolerance` returns `1e-05` for a "within 10^-5" statement and `None` for Two Sum.
- `test_render`: rendered text parses with `ast`, has no top-level code other than the import, the
  docstring, the class and constants, `ast.literal_eval` of `TESTCASES` round-trips, and a stub ending in `:`
  gets a `pass`.
- `test_solution_file`: reads a fixture file and returns the method name and cases.
- `test_runner`: a passing fixture, a wrong-answer fixture, an infinite-loop fixture (times out, reported
  as failure, run finishes within the timeout), `any_order` with `[1,0]` vs `[0,1]`, and a float case
  within `TOLERANCE`.
- `test_cli`: `fetch` with a stubbed `LeetCodeClient` writes the expected filename and does not
  overwrite; `check` on a fixture returns exit 0 / 1.

No test hits the network. `LeetCodeClient` is tested through a fake that returns canned GraphQL JSON
saved as a fixture (captured from the reference case above).

Manual verification (Phase 3, read-only against leetcode.com): `lc fetch 1` then `lc check 1` must show
2 of 2 passing on the Two Sum example, and a deliberately wrong edit must show a failure with exit 1.

## Rollout

Local developer tool only. Nothing is deployed.

1. Merge the feature branch to `main` (user's step; not done by the implementer).
2. `pip install -e .` in the repo venv to get `lc` (or use `python -m leetcode`).
3. Optional: remove or keep `get_leetcode.py` (user decides; no code depends on it).

No migrations, no data, no cron.

## Deviations (found during implementation)

- Output directory changed after implementation: generated files go to `~/leetcode/problems/` (the
  `PROBLEMS_DIR` constant in `repository.py`), not `src/leetcode/problems/`. The `.gitignore` rule for
  the old path was removed. The files are outside the repo, so nothing needs ignoring.

- `build_testcases(example_testcases, param_count, outputs)` takes the param count too: the number of
  lines per example is the parameter count, which the doc did not say.
- `LoadedSolution` also carries `tolerance` (needed by `Runner`).
- Comparison lives in `Runner`, not in the worker. The worker returns raw `actual` values only, so the
  comparison logic is tested without a subprocess. The worker gets its payload as JSON on stdin.
- `client.py` sends `User-Agent: Mozilla/5.0` and `Referer: https://leetcode.com/`. With urllib's default
  User-Agent, leetcode.com returns HTTP 403.
- Environment note, not code: this machine's network goes through Zscaler TLS inspection. Python's OpenSSL
  does not trust the corporate root that the macOS keychain has, so `fetch` fails with
  CERTIFICATE_VERIFY_FAILED. Verification was run with `SSL_CERT_FILE` pointing at a bundle built from
  `/etc/ssl/cert.pem` plus the keychain certificates, in `/tmp`. Verification was not disabled.
- `.gitignore` also ignores `*.egg-info/` (from `pip install -e .`).

## Open questions

None.

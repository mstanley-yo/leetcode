Status: implemented 2026-12-20 on develop; not merged, not deployed.

# LeetCode CLI: pandas/SQL table problems, linked-list problems, configurable problems dir

## Problem

`lc fetch` only handles problems with a `python3` snippet and single-value parameters. Two families fail:

1. **Table problems** (SQL-style, shown as pandas). Real reference cases, verified on leetcode.com 2026-12-20:
   - `big-countries` (1 table, 1 example, output "any order").
   - `combine-two-tables` (2 tables `Person`, `Address`, 1 example). Stub: `def combine_two_tables(person: pd.DataFrame, address: pd.DataFrame) -> pd.DataFrame`.
   - `second-highest-salary` (1 table, 2 examples, one output contains `null`).
   For these, metaData has `"database": true` and a `pythondata` list (one pandas statement per table, e.g.
   `Person = pd.DataFrame([], columns=[...]).astype({'personId':'Int64', ...})`). The snippet has langSlug
   `pythondata`, not `python3`, so `fetch` rejects them today. `exampleTestcases` is one JSON object per example,
   `{"headers": {"Person": [...]}, "rows": {"Person": [[1, "Wang", "Allen"], ...]}}`. Expected outputs are ASCII
   grid tables inside `<pre>`:
   ```
   <strong>Output:</strong> 
   +-------------+------------+---------+
   | name        | population | area    |
   +-------------+------------+---------+
   | Afghanistan | 25500100   | 652230  |
   ```
   The current `parse_outputs` regex stops at the first newline, so it captures an empty string for these.
2. **Linked-list problems** (`add-two-numbers`, `reverse-linked-list`). metaData params and return have
   `"type": "ListNode"`. `exampleTestcases` is one list per line (`[2,4,3]`, `[]`). Expected outputs are plain
   lists (`[7,0,8]`, `[]`). The stub refers to `ListNode` in its annotations, and the website provides that class,
   so the generated file must define it or it raises NameError at import.

The root-level helpers match these families but are outside the package and unused:
- `pdtools.py` `markdown_to_df` parses **pipe** tables (`| a | b |` with a `| -- |` separator). LeetCode serves
  **grid** tables (`+---+` borders). The format does not match, so the helper cannot parse a real output.
- `linkedlist.py` `ListNode`, `build`, `show`. Its `build`/`show` logic is what we need. The class is what the
  generated file must contain.

Third problem: `lc` writes to `~/leetcode/problems` (hard-coded in `repository.py`). It must come from a
`.toml` file, defaulting to `<repo root>/problems`.

## Requirement

1. `lc fetch N` works for table problems: `pythondata` stub, table inputs, grid-table expected output.
2. `lc fetch N` works for linked-list problems: `ListNode` class in the generated file, list inputs built
   into nodes, list outputs compared as lists.
3. `lc check` runs both kinds, same output format as today (`case n: PASS|FAIL|ERROR`, summary, exit code).
4. `pdtools.py` and `linkedlist.py` move into the package (`git mv`), so the root no longer has them. Only
   the logic that is needed is kept; the pipe-table parser is dropped (see Decisions).
5. The problems directory is read from `lc.toml`; default `<repo root>/problems`. A missing file means the
   default; a file with an unknown key is an error.
6. `lc fetch` of a problem kind we cannot convert still fails with a clear message and writes nothing.

## Design

### Principle: type-directed conversion, decided once at fetch

`fetch` reads the metaData and records, per parameter and for the return value, a **kind**: `json`,
`linked_list`, or `table`. Those kinds go into the generated file. `check` then does the conversion
from the kinds alone. The file is the contract, so `check` does not need to re-derive types from the
website or know about LeetCode's metaData format.

Generated file, new constants (all literal, read with `ast` as today):

```python
from typing import *
import pandas as pd                    # only for table problems (the snippet already has it)

class ListNode:                        # only for linked-list problems, verbatim from linkedlist.py
    def __init__(self, val=0, next=None): ...

class Solution:
    def addTwoNumbers(self, l1: ListNode | None, l2: ListNode | None) -> ListNode | None:
        pass

METHOD = 'addTwoNumbers'
PARAM_KINDS = ('linked_list', 'linked_list')
RETURN_KIND = 'linked_list'
TABLE_SETUP = []                       # table problems: the pythondata statements, in param order
ANY_ORDER = False
TOLERANCE = None
TESTCASES = [
    (([2, 4, 3], [5, 6, 4]), [7, 0, 8]),
    ...
]
```

For table problems, `PARAM_KINDS` is `('table',) * len(TABLE_SETUP)` and each input is
`{"headers": [...], "rows": [...]}` for that table, with the table name taken from the setup statement
(`Person = ...` gives `Person`). The expected output is the canonical table: a list of row dicts keyed by
column name, e.g. `[{"name": "Afghanistan", "population": 25500100, "area": 652230}]`.

### Who owns what (new and changed modules)

- **`grid_table.py`** (replaces `pdtools.py`): function `parse_grid(text: str) -> list[dict]`. Parses an ASCII
  grid table, skipping `+---+` lines, and coerces cells: `null` -> None, integers -> int, decimals -> float,
  everything else stays a string. Stdlib only. The pandas conversion does **not** live here.
- **`linked_list.py`** (replaces `linkedlist.py`): constant `LIST_NODE_SOURCE` (the class text for the
  generated file); functions `build(values, node_cls) -> node | None` and `to_values(head) -> list`. `to_values`
  is duck-typed (walks `.val` / `.next`), so it works on the solution module's own `ListNode`. No class in the
  package, so there is no second `ListNode` to confuse with the user's.
- **`html_examples.py`** (changed): `parse_outputs` returns the raw text of each `Output:` block up to
  `</pre>` or `</p>` (so grid tables are captured whole), with tags stripped and entities unescaped.
  `build_testcases(example_testcases, param_kinds, outputs)` decodes inputs per kind:
  - `json`: one JSON value per line per parameter (as today).
  - `linked_list`: one JSON list per line per parameter (same line layout as `json`).
  - `table`: one JSON object per example (one line), split into one `{headers, rows}` per table name.
  Expected values: `json`/`linked_list` = `json.loads(text)`; `table` = `parse_grid(text)`.
- **`problem.py`** (changed): adds `param_kinds`, `return_kind`, `table_setup` (tuple of statements).
- **`client.py`** (changed): derives kinds from metaData (`database: true` -> `table`; `ListNode` -> `linked_list`;
  else `json`); reads the `pythondata` snippet when present, else `python3`. Table problems have
  `param_kinds = ('table',) * len(table_setup)`. A problem whose table count and param count differ is rejected.
- **`render.py`** (changed): emits `LIST_NODE_SOURCE` when any kind is `linked_list`, plus the new constants.
- **`runner.py`** and **`_worker.py`**: the worker now:
  1. imports the solution module (as today);
  2. for `linked_list` params calls `build(value, module.ListNode)`;
  3. for `table` params execs the `TABLE_SETUP` statements in a namespace with `pd`, takes each table's
     `.dtypes`, and builds `pd.DataFrame(rows, columns=headers).astype(dtypes)`;
  4. converts the return value: `linked_list` -> `to_values`; DataFrame -> `df.to_dict("records")` with
     numpy/pandas scalars turned into plain Python (NaN/NA -> None, numpy ints/floats -> int/float,
     Timestamp -> `YYYY-MM-DD`).
  The worker imports `pandas` only when a `table` kind is present. The worker is still launched with
  `python -I <path to _worker.py>`, and it adds the package's parent directory to `sys.path` itself, so it
  can import `leetcode.linked_list` and `leetcode.pandas_convert` (below) without env vars.
  Comparison stays in `Runner`: `==`, with the existing `any_order` greedy match. Dicts compare with `==`, so
  row-dict lists get any-order matching for free, and column order never matters.
- **`pandas_convert.py`** (new, pandas-only): `build_table(rows_spec, dtypes)` and `canonical(value)`. This
  is the only module that imports pandas. It is imported by the worker only for table kinds.
- **`settings.py`** (new): class `Settings` with `problems_dir: Path`. Classmethod `load(config_path: Path)`:
  reads `tomllib`; missing file -> defaults.
- **`repository.py`** (changed): `ProblemRepository(directory)` takes the directory from `Settings`; the
  module-level `PROBLEMS_DIR` constant is removed.
- **`cli.py`** (changed): builds `Settings.load(REPO_ROOT / "lc.toml")` and passes the directory to
  `ProblemRepository`.

### Config file

Location: `<repo root>/lc.toml`, where `REPO_ROOT` = the directory that contains `pyproject.toml`, found as
`Path(__file__).resolve().parents[2]` (the layout of the editable install in `docs/leetcode-cli.md`).
`lc.toml` is gitignored, because it is where a personal absolute path would go. The repo ships
`lc.toml.example` instead.

Schema (v1 has one key):

```toml
[problems]
dir = "problems"        # relative paths resolve against the repo root; "~/x" and absolute paths are allowed
```

Missing `lc.toml` -> `dir = "problems"`. Unknown table or key -> error naming the key. The directory is
created on first write, as today.

### Failure behavior

- `fetch` validates before writing: kinds, table/param count, and every expected output parse. Any failure
  writes nothing (as today).
- `check` on a table problem without pandas installed: the worker's `ImportError` is reported as one
  `ERROR` line per case, with the install hint `pip install -e '.[pandas]'`. The CLI does not crash.
- Grid parse failure at fetch (e.g. a column count mismatch in a row): `LeetCodeError` naming the example.
- `null` in a `json` expected value (e.g. `Output: null`) stays `None` (unchanged).

### Known ceilings (deliberate)

- Dates: `Timestamp` -> `YYYY-MM-DD`. A DATETIME column with a time part will mismatch. Upgrade path: format
  from the schema type in `database_schema`.
- Floats in tables are compared with `==`. Upgrade path: use `TOLERANCE` for table comparison too.
- Only the `python3` and `pythondata` snippets are used. A problem with neither is rejected (as today).
- TreeNode and other node types are still rejected (only `ListNode` is supported).

## Files

```
pyproject.toml                       [project.optional-dependencies] pandas = ["pandas>=2"]
lc.toml.example                      [problems] dir = "problems"  (copy to lc.toml to override)
.gitignore                           + problems/, lc.toml
docs/leetcode-tables-and-lists.md    this doc
src/leetcode/grid_table.py           parse_grid()            (git mv from pdtools.py; rewritten)
src/leetcode/linked_list.py          LIST_NODE_SOURCE, build(), to_values()   (git mv from linkedlist.py; rewritten)
src/leetcode/pandas_convert.py       build_table(), canonical()   (pandas-only)
src/leetcode/settings.py             class Settings
src/leetcode/problem.py              (changed) + param_kinds, return_kind, table_setup
src/leetcode/client.py               (changed) kinds from metaData, pythondata snippet
src/leetcode/html_examples.py        (changed) parse_outputs fix, kind-aware build_testcases
src/leetcode/render.py               (changed) kinds + ListNode source
src/leetcode/_worker.py              (changed) kind-aware conversion, pandas import on demand
src/leetcode/repository.py           (changed) directory injected from Settings
src/leetcode/cli.py                  (changed) reads lc.toml
tests/test_grid_table.py             new
tests/test_linked_list.py            new
tests/test_pandas_convert.py         new; skipped with a message if pandas is not installed
tests/test_settings.py               new
tests/test_html_examples.py          (extended) grid output, multi-example, table inputs
tests/test_render.py, test_runner.py, test_cli.py   (extended)
```

Removed: root `pdtools.py`, root `linkedlist.py` (moved, not copied).

## Tests

- `test_grid_table`: the Big Countries output parses to 2 row dicts with the right types; a `null` cell
  becomes None; a grid with ragged rows raises.
- `test_linked_list`: `build([2,4,3], Node)` then `to_values` round-trips; `build([])` is None.
- `test_html_examples`: the Second Highest Salary statement yields 2 outputs, the second is the `null` table
  (the regex fix); Add Two Numbers yields `[7,0,8]`, `[0]`, `[8,9,9,9,0,0,0,1]`; Big Countries inputs decode
  to one `{headers, rows}` table.
- `test_settings`: missing file -> default; `dir` relative vs absolute vs `~`; unknown key -> error.
- `test_render`: a linked-list problem renders a `ListNode` class before the solution and the kind
  constants round-trip through `ast.literal_eval`.
- `test_runner`: a linked-list solution passes `addTwoNumbers`; a table solution (with pandas) passes
  `big_countries`; `any_order` on row lists; missing pandas gives an `ERROR` line, not a crash (use a
  subprocess env that hides pandas).
- `test_pandas_convert`: `canonical` turns NaN -> None and numpy int64 -> int.
- Live (Phase 3, read-only against leetcode.com): `lc fetch` for `reverse-linked-list`, `big-countries`,
  `combine-two-tables`, `second-highest-salary`, and `lc check` on a hand-written correct solution for each
  (scratch copies outside the repo). Add-two-numbers and reverse-linked-list are checked the same way.

## Rollout

Local developer tool. Nothing is deployed.

1. Install the pandas extra: `.venv/bin/pip install -e '.[pandas]'` (required to `check` table problems).
2. Merge `develop` into `main` (user's step).
3. Move the existing stub: `mv ~/leetcode/problems/q1_two_sum.py <repo>/problems/` (user's step; the default
   changed, so the old file is no longer found by `lc check 1`).

No migrations, no data, no cron.

## Decisions

| Question | Decision | Why |
|---|---|---|
| Config file location | repo-root `lc.toml`, gitignored, with `lc.toml.example` tracked | Default dir is repo-relative, so the config sits beside it; gitignore keeps personal paths out of commits. |
| pandas | optional extra `[pandas]` | Fetch and non-table checks stay stdlib; only table problems need pandas. |
| pdtools pipe-table parser | dropped | LeetCode serves only grid tables (verified); the unused path would be untested. |
| `problems/` in git | gitignored | Same choice as for the old src path; solutions stay local and `lc fetch` regenerates stubs. |
| `lc.toml` unknown keys | error | Typos fail loudly instead of silently using the default. |

## Deviations (found during implementation)

- Table problems use a single parameter kind, `PARAM_KINDS = ('tables',)`: each example's input is one
  object with all tables, and the worker expands it into one positional DataFrame per `TABLE_SETUP` statement.
  The design had one kind per table; the single kind matches how LeetCode sends the data.
- `build_testcases(example_testcases, param_kinds, return_kind, outputs)`: the design had a different
  argument list. The return kind is needed to choose between the grid parser and JSON.
- Pandas stubs are a top-level function, not a `Solution` method. The worker calls the top-level function
  when the module has no `Solution` class.
- Null: the statements write SQL NULL as `null` or `Null`, so the grid parser accepts both, case-insensitively.
  Known ceiling: a literal string `null` in a table would be read as NULL.
- The output block ends at the next `<strong>`. Add Two Numbers puts `Explanation:` in the same `<pre>` as
  the output, and the design missed that.
- `client.py` wraps `http.client.HTTPException` (a truncated response raised `IncompleteRead` on the
  problem-list download). This is not an `OSError`.
- A table solution that returns None fails as `ERROR AttributeError: 'NoneType' object has no attribute 'to_dict'`.
  This is correct but not a friendly message. Ceiling: it is not special-cased.
- Commit history: the fixes `0e5de0d`, `a0bd690`, `c7f16c8` were committed by `-a` while the new modules
  were still untracked, so those intermediate commits do not import on their own. The feature commit
  `8effa7e` adds the new modules. Not rewritten, since nothing is pushed.

## Verification (live, against leetcode.com)

- Fetched 2 Add Two Numbers, 206 Reverse Linked List, 175 Combine Two Tables, 176 Second Highest Salary,
  595 Big Countries. Hand-written correct solutions in `/tmp/lc-scratch` (outside the repo) pass all cases:
  3/3, 3/3, 1/1, 2/2, 1/1.
- Without pandas installed, a table problem reports one `ERROR` line with the install hint and exit 1.
- `lc.toml` with `dir = "/tmp/..."` redirects `fetch`. An unknown key gives an error naming the key.

## Open questions

None.

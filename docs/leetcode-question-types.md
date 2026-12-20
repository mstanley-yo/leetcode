Status: implemented 2026-12-20 on develop; not merged, not deployed.

# LeetCode CLI: binary trees, design classes, graph nodes

## Problem

`lc fetch` rejects three question shapes. Sampled on 2026-12-20 (150 free problems, plus targeted probes):

| Shape | Share of free problems | Reference case | What fails today |
|---|---|---|---|
| Binary tree (`TreeNode`) | ~3% | `binary-tree-inorder-traversal` (94) | `_kind` raises "TreeNode not supported" |
| Design / class (`classname`, `methods`) | ~3% | `lru-cache` (146), `design-a-food-rating-system` | rejected: "design-class problems are not supported yet" |
| Graph node (`class Node`) | few | `clone-graph` (133) | `integer[][]` input is treated as plain JSON; stub expects `Node` objects |

Shell problems (`metaData.shell: true`, bash only, e.g. `tenth-line` 193) are **out of scope** for this change
(see Decisions). They are rejected at `fetch` with a clear message.

Facts verified from the live data (2026-12-20):

- **Trees.** `exampleTestcases` is one level-order list per line, e.g. `[1,null,2,3]`. The stub has a commented
  `TreeNode` class (the file must define it, as for `ListNode`). Outputs use the existing `<strong>Output:</strong>`
  block with `<span class="example-io">[1,3,2]</span>` inside, which the current parser already captures.
- **Design.** `metaData.classname` = `LRUCache`; `metaData.methods` lists each method's params and return type.
  `exampleTestcases` is two lines per example: `["LRUCache","put",...]` (method names, constructor first) and
  `[[2],[1,1],...]` (argument lists aligned with the names). The output is a list aligned to the names, with `null`
  for the constructor and for void methods: `[null, null, null, 1, null, -1, null, -1, 3, 4]`.
  **Finding:** the output block is `<strong>Output</strong>` (no colon), so `parse_outputs` finds nothing today.
  Strings in outputs are HTML-escaped (`&quot;kimchi&quot;`), which `html.unescape` already handles.
- **Graph.** `clone-graph` has `metaData.params = [{"type": "integer[][]"}]` and `metaData.return.type = "boolean"`
  (wrong: the real return is a `Node`). Its stub defines `class Node` (`val`, `neighbors`). Input
  `[[2,4],[1,3],[2,4],[1,3]]` is the adjacency list of a 4-node graph where node *i* has `val = i`. Expected output is
  the same adjacency-list form. The empty graph is `[]` (the solver returns `None`).

## Requirement

1. `lc fetch N` succeeds for trees, design classes and clone-graph-style graphs, and the generated file contains
   everything `check` needs.
2. `lc check` runs each shape and reports `PASS`/`FAIL`/`ERROR` per case, same output format as today.
3. Existing shapes (json, linked list, tables) behave exactly as now. Existing generated files keep working.
4. Unsupported shapes (shell, JavaScript-only design problems, other `Node` problems such as
   copy-list-with-random-pointer) fail at `fetch` with a clear message and write nothing.

## Design

### Principle: type-directed conversion, decided once at fetch

As before, `fetch` decides every kind and writes it into the generated file. `check` never re-reads metaData.
The generated file gets two new constants, `CALL_MODE` and `CLASS_NAME`, alongside `PARAM_KINDS`/`RETURN_KIND`.

| Constant | Values |
|---|---|
| `CALL_MODE` | `"function"` (module-level function or `Solution` method, as now), `"class"` (design replay) |
| `PARAM_KINDS` items | `"json"`, `"linked_list"`, `"tree"`, `"graph"`, `"tables"`, `"operations"` |
| `RETURN_KIND` | `"json"`, `"linked_list"`, `"tree"`, `"graph"`, `"table"` |

`"operations"` takes two lines per example (method names, argument lists). `"tables"` one line, as now.
`CLASS_NAME` is the class name for `"class"` mode, `None` otherwise.

### Who owns what

One concern per module; function modules where there is no state.

- **`tree.py`** (new): `TREE_NODE_SOURCE` (class text for generated files), `build_tree(levels, node_cls)` (LeetCode
  level-order list to nodes, `null` = missing child), `to_levels(root)` (nodes to level-order list, trailing `null`s
  trimmed). Duck-typed on `val`/`left`/`right`, like `linked_list.py`.
- **`graph.py`** (new): `build_graph(adjacency, node_cls)` (node *i* gets `val = i`, returns the node with `val = 1`,
  or `None` for `[]`), `to_adjacency(start)` (BFS from a node, nodes ordered by `val`, returns the adjacency list;
  `None` gives `[]`). Duck-typed on `val`/`neighbors`. The stub defines `Node`, so no source constant is needed.
- **`operations.py`** (new): `replay(cls, names, arg_lists) -> list` creates `cls(*args)` for the first name and calls
  each later method on that instance. Returns one result per name (`None` for the constructor and void methods).
  The only class-call logic in the package.
- **`html_examples.py`** (changed): `parse_outputs` accepts `<strong>Output:?</strong>`. `build_testcases` counts lines
  per kind (`operations` = 2, `tables` = 1, others = 1 per parameter). For `"operations"` the case args are
  `(names, arg_lists)`.
- **`client.py`** (changed): classification (table below). Shell and other unsupported shapes raise `LeetCodeError`.
- **`problem.py`** (changed): adds `call_mode`, `class_name`. `param_kinds`/`return_kind` gain the new values.
- **`render.py`** (changed): emits `TREE_NODE_SOURCE` when a tree kind is used; emits `CALL_MODE` and `CLASS_NAME`.
- **`loaded_solution.py`** (changed): adds `call_mode`, `class_name`.
- **`solution_file.py`** (changed): reads `CALL_MODE` and `CLASS_NAME` as optional, defaulting to `"function"` and `None`.
  Files fetched before this change have neither, so they must keep loading.
- **`runner.py`** (changed, same class): the worker payload adds `call_mode` and `class_name`.
- **`_worker.py`** (changed): handles `"tree"` and `"graph"` param/return kinds (using `module.TreeNode` and
  `module.Node`), and `"class"` mode (calls `replay` with `module.<CLASS_NAME>`). Still adds the package parent to
  `sys.path`, so it stays stdlib-plus-package.

### Classification at fetch (`client.py`)

| metaData / stub signal | call_mode | param_kinds | return_kind |
|---|---|---|---|
| `classname` present | `class` | `("operations",)` | `json` |
| `database` true | `function` | `("tables",)` | `table` |
| param or return type `TreeNode` | `function` | `tree` per param | `tree` |
| stub defines `class Node` and a param type `integer[][]` | `function` | `graph` per param | `graph` |
| `ListNode` | `function` | `linked_list` | `linked_list` |
| `shell` true | rejected: "shell problems are not supported yet" | | |
| anything else | `function` | `json` | `json` |

Any other `Node` type is rejected: `"Node" problems other than graph are not supported yet`. The graph return type
comes from the stub, not metaData, since metaData says `boolean` for clone-graph.

### Execution

- **Function mode** (unchanged): the worker imports the file, calls `Solution.<method>` (or the top-level function),
  converts args by kind, converts the return by kind.
- **Class mode**: `expected` is a list aligned to the method names. The worker calls
  `replay(getattr(module, CLASS_NAME), names, arg_lists)` and returns the list. `any_order` is always `False`.

### Failure behavior

- Unsupported shape (shell, JavaScript-only design problem with no python3 snippet, other `Node` type): `fetch`
  fails with a message and writes nothing.
- Class mode: an exception in a method is an `ERROR` for that case, as now. An unknown method name fails `fetch`,
  since the names come from the example.
- Tree or graph input that is not a valid level list or adjacency list: `ERROR` for that case, with the text.

### Known ceilings (deliberate)

- Graph detection depends on the stub containing `class Node`. A future graph problem with another input shape
  is rejected at fetch when the param type does not match, not misread.
- `to_levels` trims trailing `null`s, the same as LeetCode's own serialization.
- Design problems compare the whole output list, so one wrong method result fails the whole case (the website's
  behaviour too).

## Files

```
src/leetcode/tree.py              build_tree, to_levels, TREE_NODE_SOURCE   (new)
src/leetcode/graph.py             build_graph, to_adjacency                 (new)
src/leetcode/operations.py        replay                                    (new)
src/leetcode/problem.py           (changed) call_mode, class_name
src/leetcode/loaded_solution.py   (changed) call_mode, class_name
src/leetcode/client.py            (changed) classification
src/leetcode/html_examples.py     (changed) Output:? and lines per kind
src/leetcode/render.py            (changed) CALL_MODE, CLASS_NAME, TREE_NODE_SOURCE
src/leetcode/solution_file.py     (changed) CALL_MODE, CLASS_NAME
src/leetcode/runner.py            (changed) payload fields
src/leetcode/_worker.py           (changed) tree, graph, class mode
tests/test_tree.py                (new)
tests/test_graph.py               (new)
tests/test_operations.py          (new)
tests/test_client_classify.py     (new)
tests/test_html_examples.py, test_render.py, test_runner.py, test_solution_file.py   (extended)
```

## Tests

- `test_tree`: `[1,null,2,3]` builds the LeetCode tree and `to_levels` returns `[1,null,2,3]`; `[]` gives `None`;
  `[1,2,3,4,5,null,8,null,null,6,7,9]` round-trips.
- `test_graph`: `[[2,4],[1,3],[2,4],[1,3]]` round-trips through `build_graph`/`to_adjacency`; `[[]]` gives one node;
  `[]` gives `None` and back `[]`.
- `test_operations`: `replay` on a small fixture class returns the expected list with `None` for constructor and
  void methods.
- `test_html_examples`: the lru-cache output block (no colon) is found; two-line-per-example inputs decode to
  `(names, arg_lists)`.
- `test_client_classify`: canned metaData/stub for each shape maps to its row in the classification table;
  shell, JavaScript-only and other `Node` problems raise `LeetCodeError`.
- `test_render`: class mode renders `CALL_MODE`/`CLASS_NAME`; a tree problem defines `TreeNode` before the solution.
- `test_runner`: a tree solution passes inorder traversal; a graph solution passes clone-graph; a class-mode fixture
  passes an LRU-style replay.
- Live (Phase 3, read-only against leetcode.com): fetch 94, 146, 133; check each against a scratch correct solution
  kept outside the repo (inorder traversal, OrderedDict LRU, BFS clone).

## Rollout

Local developer tool. Nothing is deployed.

1. Reinstall the venv after merge (no new dependencies): `.venv/bin/pip install -e '.[pandas]'`.
2. Merge `develop` into `main` (user's step).
3. Problems fetched before this change keep working. Re-fetch only if you want the new constants.

No migrations, no data, no cron.

## Decisions

| Question | Decision | Why |
|---|---|---|
| Shell in v1 | Deferred: rejected at `fetch` | Expected outputs are prose only (`tenth-line`: "which is: Line 10"), so `check` cannot tell right from wrong. Run-only output would look like a verdict without being one. |
| Delivery | Trees, design classes and graphs in one change; shell later | The three share one pattern (type-directed conversion in the worker, plus a classifier). Splitting graph out would add a release for about 60 lines. |
| Graph detection | Stub-based: `class Node` plus an `integer[][]` input | Matches clone-graph; a narrow rule fails loudly at fetch instead of misreading other shapes. |
| Missing `CALL_MODE`/`CLASS_NAME` in old files | Default to `"function"`/`None` on load | Files fetched before this change keep working without re-fetching. |

## Deviations (found during implementation)

- **The clone-graph stub defines `Node` inside a string literal** (a triple-quoted block at the top of the
  snippet), so the class is not defined on the website either. Generated graph files get `GRAPH_NODE_SOURCE`
  (in `graph.py`), the same treatment as `ListNode` and `TreeNode`. Not in the design.
- `CALL_MODE` and `CLASS_NAME` are optional on load (defaults `"function"` and `None`), as the design said; the
  design had them required in `solution_file.py`, which the Rollout section contradicts. Old files load.
- `runner.py` keeps one `Runner` class. The design's `python_runner.py` split was unnecessary without shell.
  `compare.py` was not needed for the same reason.
- `LINES_PER_KIND` in `html_examples.py` holds only `"operations": 2`; every other kind takes one line.
  Design problems pass their two lines as `(names, arg_lists)`.
- Design-problem outputs have no colon (`<strong>Output</strong>`). `parse_outputs` accepts both forms.
- `METHOD` is `""` for design problems (metaData has no `name`), and `replay` is used instead of a method call.

## Verification (live, against leetcode.com)

- Fetched 94 (binary tree inorder), 146 (LRU cache), 133 (clone graph). Scratch solutions kept outside the repo
  pass: 4/4, 1/1, 3/3.
- Regression: earlier problems 2, 175, 176, 206, 595 still pass their scratch solutions (3/3, 1/1, 2/2, 3/3, 1/1).
- Rejections: shell `193` fails with "shell problems are not supported yet"; another `Node` problem `138` fails
  with "Node problems other than graph are not supported yet"; both write nothing.
- Also fetched `2296` (design-a-text-editor): a design problem that now fetches correctly.
- Unit tests: 68 pass.

## Open questions

None.

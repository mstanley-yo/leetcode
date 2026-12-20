import json
import unittest
from unittest import mock

from leetcode import client
from leetcode.errors import LeetCodeError

STUB_PY = "class Solution:\n    def f(self):\n        "


def question(meta, stub=STUB_PY, examples="1", content="<p><strong>Output:</strong> 1</p>"):
    return {
        "data": {
            "question": {
                "questionFrontendId": "1",
                "title": "T",
                "titleSlug": "t",
                "content": content,
                "exampleTestcases": examples,
                "metaData": json.dumps(meta),
                "codeSnippets": [{"langSlug": "python3", "code": stub}],
            }
        }
    }


def fetch(meta, **kw):
    """Canned metaData, stub and example/output text; kw overrides question() arguments."""
    with mock.patch.object(client.LeetCodeClient, "_request", return_value=question(meta, **kw)):
        return client.LeetCodeClient().get_question("t")


class ClassifyTest(unittest.TestCase):
    def test_plain_json(self):
        p = fetch({"name": "f", "params": [{"type": "integer"}], "return": {"type": "integer"}})
        self.assertEqual((p.call_mode, p.param_kinds, p.return_kind), ("function", ("json",), "json"))

    def test_tree(self):
        p = fetch({"name": "f", "params": [{"type": "TreeNode"}], "return": {"type": "list<integer>"}},
                  examples="[1,null,2]", content="<p><strong>Output:</strong> [1,2]</p>")
        self.assertEqual((p.param_kinds, p.return_kind), (("tree",), "json"))

    def test_design_class(self):
        p = fetch({"classname": "LRUCache", "params": [{"type": "integer[]"}, {"type": "integer[]"}],
                   "return": {"type": "list<String>"}},
                  examples='["LRUCache","get"]\n[[2],[1]]',
                  content="<p><strong>Output</strong>\n[null, -1]\n\n<strong>Explanation</strong></p>")
        self.assertEqual((p.call_mode, p.class_name, p.param_kinds, p.return_kind),
                         ("class", "LRUCache", ("operations",), "json"))

    def test_graph_from_stub(self):
        stub = '"""\n# Definition for a Node.\nclass Node:\n    pass\n"""\nclass Solution:\n    def g(self):\n        '
        p = fetch({"name": "g", "params": [{"type": "integer[][]"}], "return": {"type": "boolean"}}, stub=stub,
                  examples="[[2],[1]]", content="<p><strong>Output:</strong> [[2],[1]]</p>")
        self.assertEqual((p.param_kinds, p.return_kind), (("graph",), "graph"))

    def test_shell_rejected(self):
        with self.assertRaisesRegex(LeetCodeError, "shell"):
            fetch({"shell": True, "manual": True})

    def test_other_node_type_rejected(self):
        stub = "class Node:\n    pass\nclass Solution:\n    def g(self):\n        "
        with self.assertRaisesRegex(LeetCodeError, "other than graph"):
            fetch({"name": "g", "params": [{"type": "Node"}], "return": {"type": "Node"}}, stub=stub)


if __name__ == "__main__":
    unittest.main()

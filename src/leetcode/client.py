import http.client
import json
import ssl
import urllib.error
import urllib.request
from typing import Any

from leetcode.errors import LeetCodeError
from leetcode.html_examples import build_testcases, parse_outputs, parse_tolerance
from leetcode.problem import Problem
from leetcode.retry import retry

PROBLEMS_LIST_URL = "https://leetcode.com/api/problems/all/"
GRAPHQL_URL = "https://leetcode.com/graphql/"
TIMEOUT_SECONDS = 15
# leetcode.com rejects urllib's default User-Agent with 403; send what the website sends.
HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://leetcode.com/",
}
QUESTION_QUERY = """
query getQuestion($titleSlug: String!) {
  question(titleSlug: $titleSlug) {
    questionFrontendId
    title
    titleSlug
    content
    exampleTestcases
    metaData
    codeSnippets { langSlug code }
  }
}
"""


class LeetCodeClient:
    """The only module that talks to leetcode.com."""

    def resolve_slug(self, number: int) -> str:
        data = self._request(PROBLEMS_LIST_URL)
        for pair in data["stat_status_pairs"]:
            stat = pair["stat"]
            if stat["frontend_question_id"] == number:
                return stat["question__title_slug"]
        raise LeetCodeError(f"problem {number} not found")

    def get_question(self, slug: str) -> Problem:
        body = {"query": QUESTION_QUERY, "variables": {"titleSlug": slug}}
        q = (self._request(GRAPHQL_URL, body).get("data") or {}).get("question")
        if not q:
            raise LeetCodeError(f"no question data for {slug}")

        meta = json.loads(q["metaData"])
        if meta.get("shell"):
            raise LeetCodeError("shell problems are not supported yet")

        python_stub = _snippet(q, "python3")
        call_mode, class_name = "function", None
        table_setup: tuple[str, ...] = ()
        if meta.get("classname"):
            call_mode, class_name = "class", meta["classname"]
            param_kinds, return_kind = ("operations",), "json"
            lang = "python3"
        elif meta.get("database"):
            table_setup = tuple(meta.get("pythondata") or ())
            if not table_setup:
                raise LeetCodeError(f"{slug} is a table problem with no pythondata")
            param_kinds, return_kind = ("tables",), "table"
            lang = "pythondata"
        else:
            node_stub = "class Node" in (python_stub or "")
            param_kinds = tuple(_param_kind(p["type"], node_stub) for p in meta["params"])
            return_kind = "graph" if node_stub else _kind(meta["return"]["type"])
            lang = "python3"

        stub = _snippet(q, lang)
        if stub is None:
            raise LeetCodeError(f"{slug} has no {lang} snippet")

        content = q["content"] or ""
        return Problem(
            number=int(q["questionFrontendId"]),
            title=q["title"],
            slug=q["titleSlug"],
            statement_html=content,
            method_name=meta.get("name", ""),
            python_stub=stub,
            testcases=build_testcases(q["exampleTestcases"], param_kinds, return_kind, parse_outputs(content)),
            any_order="in any order" in content,
            tolerance=parse_tolerance(content),
            param_kinds=param_kinds,
            return_kind=return_kind,
            table_setup=table_setup,
            call_mode=call_mode,
            class_name=class_name,
        )

    def _request(self, url: str, body: dict | None = None) -> Any:
        try:
            return _fetch_json(url, body)
        except (OSError, ValueError, http.client.HTTPException) as e:  # IncompleteRead is not an OSError
            raise LeetCodeError(f"request to {url} failed: {e}") from e


@retry(attempts=3, base_delay=1.0, should_retry=lambda e: _is_transient(e))
def _fetch_json(url: str, body: dict | None) -> Any:
    """One HTTP call. Read inside the retried call, so a truncated body is retried too."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
        return json.load(resp)


def _is_transient(e: Exception) -> bool:
    """Timeouts, dropped or truncated connections, 429 and 5xx. Not 403/404, bad JSON, or TLS errors."""
    if isinstance(e, urllib.error.HTTPError):
        return e.code == 429 or e.code >= 500
    if isinstance(e, urllib.error.URLError) and isinstance(e.reason, ssl.SSLError):
        return False
    return isinstance(e, (urllib.error.URLError, http.client.HTTPException, TimeoutError))


def _snippet(q: dict, lang: str) -> str | None:
    return next((s["code"] for s in q["codeSnippets"] if s["langSlug"] == lang), None)


def _kind(type_name: str) -> str:
    if type_name == "ListNode":
        return "linked_list"
    if type_name == "TreeNode":
        return "tree"
    return "json"


def _param_kind(type_name: str, node_stub: bool) -> str:
    if node_stub:
        if type_name == "integer[][]":
            return "graph"
        raise LeetCodeError("Node problems other than graph are not supported yet")
    return _kind(type_name)

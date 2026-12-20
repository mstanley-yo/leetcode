import json
import urllib.request
from typing import Any

from leetcode.errors import LeetCodeError
from leetcode.html_examples import build_testcases, parse_outputs, parse_tolerance
from leetcode.problem import Problem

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
        if "classname" in meta or "methods" in meta:
            raise LeetCodeError("design-class problems are not supported yet")
        stub = next(
            (s["code"] for s in q["codeSnippets"] if s["langSlug"] == "python3"), None
        )
        if stub is None:
            raise LeetCodeError(f"{slug} has no python3 snippet")

        content = q["content"] or ""
        return Problem(
            number=int(q["questionFrontendId"]),
            title=q["title"],
            slug=q["titleSlug"],
            statement_html=content,
            method_name=meta["name"],
            python_stub=stub,
            testcases=build_testcases(
                q["exampleTestcases"], len(meta["params"]), parse_outputs(content)
            ),
            any_order="in any order" in content,
            tolerance=parse_tolerance(content),
        )

    def _request(self, url: str, body: dict | None = None) -> Any:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
                return json.load(resp)
        except (OSError, ValueError) as e:
            raise LeetCodeError(f"request to {url} failed: {e}") from e

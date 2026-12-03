import base64
from typing import Any

import httpx

API_URL = "https://api.github.com"
TIMEOUT_SECONDS = 60.0
MAIN = "main"
AUTO_MERGE = """
mutation($pull: ID!) {
  enablePullRequestAutoMerge(input: {pullRequestId: $pull, mergeMethod: SQUASH}) { clientMutationId }
}
"""


class AutoMergeRefused(Exception):
    pass


def clone_url(repository: str) -> str:
    return f"https://github.com/{repository}.git"


def git_auth(token: str) -> dict[str, str]:
    credentials = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    return {
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
        "GIT_CONFIG_VALUE_0": f"Authorization: Basic {credentials}",
    }


def client(token: str) -> httpx.Client:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    return httpx.Client(base_url=API_URL, headers=headers, timeout=TIMEOUT_SECONDS)


def open_pull_request(token: str, repository: str, branch: str, title: str, body: str) -> dict[str, Any]:
    pull = {"title": title, "head": branch, "base": MAIN, "body": body}
    with client(token) as github:
        response = github.post(f"/repos/{repository}/pulls", json=pull)
        response.raise_for_status()
    return response.json()


def enable_auto_merge(token: str, pull: dict[str, Any]) -> None:
    request = {"query": AUTO_MERGE, "variables": {"pull": pull["node_id"]}}
    with client(token) as github:
        response = github.post("/graphql", json=request)
        response.raise_for_status()
    if "errors" in response.json():
        raise AutoMergeRefused(f"{pull['html_url']}: {response.json()['errors']}")

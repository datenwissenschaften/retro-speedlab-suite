import hmac
import json
from hashlib import sha256

import httpx
import respx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from retrospeedlab.backend.alerts.bugsink import BugsinkAlerts
from retrospeedlab.backend.alerts.rules import ALERTS
from retrospeedlab.backend.config import GITHUB_WEBHOOK_SECRET
from retrospeedlab.backend.github.router import github_router
from retrospeedlab.backend.github.security import security_alert
from retrospeedlab.backend.github.signature import PREFIX, signed

REPOSITORY = {"name": "retro-speedlab-core", "html_url": "https://github.com/RetroSpeedLab/retro-speedlab-core"}
OWNER = {"login": "datenwissenschaften", "type": "User"}
PULL_URL = "https://github.com/RetroSpeedLab/retro-speedlab-core/pull/12"
app = FastAPI()
app.include_router(
    github_router(BugsinkAlerts("https://bugs.example.com/api", "token", "https://alerts-key@bugs.example.com/12"))
)
client = TestClient(app)


def signature(body: bytes, secret: str) -> str:
    return PREFIX + hmac.new(secret.encode(), body, sha256).hexdigest()


def pull(action: str, merged: bool, user: dict[str, str]) -> dict[str, object]:
    found = {
        "number": 12,
        "title": "Faster beam",
        "user": user,
        "merged": merged,
        "html_url": PULL_URL,
        "head": {"ref": "faster-beam"},
        "body": None,
    }
    return {"action": action, "repository": REPOSITORY, "pull_request": found}


def test_only_the_body_signed_with_the_secret_passes() -> None:
    body = b'{"zen": "Keep it logically awesome."}'
    assert signed(body, signature(body, "secret"), "secret")
    assert not signed(body, signature(body, "other"), "secret")
    assert not signed(body + b" ", signature(body, "secret"), "secret")
    assert not signed(body, "sha1=" + signature(body, "secret").removeprefix(PREFIX), "secret")


def test_an_unsigned_event_is_refused_and_a_signed_one_accepted() -> None:
    body = json.dumps(pull("opened", False, OWNER)).encode()
    headers = {"X-GitHub-Event": "pull_request", "Content-Type": "application/json"}

    forged = client.post("/github/webhook", content=body, headers={**headers, "X-Hub-Signature-256": "sha256=0"})
    assert forged.status_code == 401
    signed_headers = {**headers, "X-Hub-Signature-256": signature(body, GITHUB_WEBHOOK_SECRET)}
    assert client.post("/github/webhook", content=body, headers=signed_headers).status_code == 204


def deliver(event: str, payload: dict[str, object]) -> None:
    body = json.dumps(payload).encode()
    headers = {
        "X-GitHub-Event": event,
        "X-Hub-Signature-256": signature(body, GITHUB_WEBHOOK_SECRET),
        "Content-Type": "application/json",
    }
    assert client.post("/github/webhook", content=body, headers=headers).status_code == 204


def dependabot(action: str) -> dict[str, object]:
    alert = {
        "number": 4,
        "html_url": "https://x/a/4",
        "security_advisory": {"severity": "low", "summary": "Sandbox escape"},
        "dependency": {"package": {"name": "aim"}},
    }
    return {"action": action, "repository": REPOSITORY, "alert": alert}


@respx.mock
def test_a_security_alert_is_a_bugsink_issue_until_github_reports_it_fixed() -> None:
    stored = respx.post("https://bugs.example.com/api/12/store/").mock(return_value=httpx.Response(200, json={}))
    issue = {"id": "s1", "transaction": "security_alert:retro-speedlab-core dependabot #4", "is_resolved": False}
    respx.get("https://bugs.example.com/api/issues/", params={"project": "12"}).mock(
        return_value=httpx.Response(200, json={"results": [issue], "next": None})
    )
    resolved = respx.post("https://bugs.example.com/api/issues/s1/resolve/").mock(
        return_value=httpx.Response(200, json=issue)
    )

    deliver("dependabot_alert", dependabot("created"))
    deliver("dependabot_alert", dependabot("fixed"))

    [event] = [json.loads(call.request.content) for call in stored.calls]
    assert event["transaction"] == issue["transaction"]
    assert event["exception"]["values"] == [
        {
            "type": "GitHub security alert",
            "value": "Dependabot in retro-speedlab-core: low: Sandbox escape in aim https://x/a/4",
        }
    ]
    assert resolved.call_count == 1


def test_only_opening_and_closing_security_actions_count() -> None:
    rule = ALERTS.rules.security_alert
    assert security_alert(rule, "dependabot_alert", dependabot("reintroduced")).opened
    assert not security_alert(rule, "dependabot_alert", dependabot("dismissed")).opened
    assert security_alert(rule, "dependabot_alert", dependabot("assigned")) is None
    assert security_alert(rule, "release", dependabot("created")) is None


@respx.mock
def test_a_merged_pull_request_resolves_the_bugsink_issues_its_body_names() -> None:
    api = "https://bugs.example.com/api"
    respx.get(f"{api}/issues/RETRO-SPEEDLAB-BACKEND-7/").mock(
        return_value=httpx.Response(200, json={"is_resolved": False, "project": 3})
    )
    respx.get(f"{api}/issues/RETRO-SPEEDLAB-OPS-2/").mock(
        return_value=httpx.Response(200, json={"is_resolved": False, "project": 12})
    )
    respx.get(f"{api}/releases/", params={"project": "3"}).mock(
        return_value=httpx.Response(200, json={"results": [{"version": "2026.11.24"}], "next": None})
    )
    respx.get(f"{api}/releases/", params={"project": "12"}).mock(
        return_value=httpx.Response(200, json={"results": [], "next": None})
    )
    next_release = respx.post(f"{api}/issues/RETRO-SPEEDLAB-BACKEND-7/resolve-next/").mock(
        return_value=httpx.Response(200, json={})
    )
    resolved = respx.post(f"{api}/issues/RETRO-SPEEDLAB-OPS-2/resolve/").mock(return_value=httpx.Response(200, json={}))
    comments = respx.post(f"{api}/issue-comments/").mock(return_value=httpx.Response(201, json={}))
    body = "\n".join(["Fixes the crash.", "", "Bugsink: RETRO-SPEEDLAB-BACKEND-7", "Bugsink: RETRO-SPEEDLAB-OPS-2"])
    opened = pull("opened", False, OWNER)
    deliver("pull_request", opened)
    deliver("pull_request", {**opened, "action": "closed", "pull_request": {**opened["pull_request"], "body": body}})
    assert (next_release.call_count, resolved.call_count, comments.call_count) == (0, 0, 0)

    merged = pull("closed", True, OWNER)
    deliver("pull_request", {**merged, "pull_request": {**merged["pull_request"], "body": body}})

    assert (next_release.call_count, resolved.call_count) == (1, 1)
    assert json.loads(comments.calls[0].request.content) == {
        "issue": "RETRO-SPEEDLAB-BACKEND-7",
        "comment": f"Resolved: its fix {PULL_URL} is merged",
    }

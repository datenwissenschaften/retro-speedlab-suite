from datetime import datetime
from uuid import uuid4

import httpx
from loguru import logger
from sentry_sdk.utils import Dsn

from retrospeedlab.bugsink import bugsink_client, every_page

from ..config import STAGE
from .finding import Finding, Key
from .rules import Severity

TIMEOUT_SECONDS = 15.0
SEPARATOR = ":"
LEVELS = {Severity.CRITICAL: "error", Severity.WARNING: "warning"}


def transaction(key: Key) -> str:
    return SEPARATOR.join(key)


def alert_key(transaction: str) -> Key:
    rule, _, subject = transaction.partition(SEPARATOR)
    return rule, subject


def event(finding: Finding, now: datetime) -> dict[str, object]:
    return {
        "event_id": uuid4().hex,
        "timestamp": now.isoformat(),
        "platform": "python",
        "level": LEVELS[finding.severity],
        "environment": STAGE,
        "transaction": transaction(finding.key),
        "fingerprint": list(finding.key),
        "tags": {"rule": finding.rule, "subject": finding.subject, "severity": finding.severity},
        "extra": {"value": finding.value, "unit": finding.unit},
        "exception": {"values": [{"type": finding.title, "value": finding.cause}]},
    }


class BugsinkAlerts:
    def __init__(self, api_base: str, token: str, dsn: str) -> None:
        self.api_base = api_base
        self.token = token
        parsed = Dsn(dsn)
        self.project = parsed.project_id
        self.store = f"{parsed.scheme}://{parsed.netloc}{parsed.path}api/{parsed.project_id}/store/"
        self.store_auth = {"X-Sentry-Auth": parsed.to_auth().to_header()}

    def api(self) -> httpx.AsyncClient:
        return bugsink_client(self.api_base, self.token, TIMEOUT_SECONDS)

    async def open_alerts(self) -> dict[Key, str]:
        async with self.api() as client:
            issues = await every_page(client, "/issues/", {"project": self.project})
        return {alert_key(issue["transaction"]): issue["id"] for issue in issues if not issue["is_resolved"]}

    async def report(self, finding: Finding, now: datetime) -> None:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
            (await client.post(self.store, headers=self.store_auth, json=event(finding, now))).raise_for_status()

    async def resolve(self, issue: str) -> None:
        async with self.api() as client:
            (await client.post(f"/issues/{issue}/resolve/")).raise_for_status()

    async def resolve_fixed(self, issue: str, fix: str) -> None:
        async with self.api() as client:
            found = (await client.get(f"/issues/{issue}/")).raise_for_status().json()
            if found["is_resolved"]:
                return
            releases = (await client.get("/releases/", params={"project": found["project"]})).raise_for_status()
            how = "resolve-next" if releases.json()["results"] else "resolve"
            (await client.post(f"/issues/{issue}/{how}/")).raise_for_status()
            comment = {"issue": issue, "comment": f"Resolved: its fix {fix} is merged"}
            (await client.post("/issue-comments/", json=comment)).raise_for_status()

    async def track(self, found: Finding, opened: bool, now: datetime) -> None:
        if opened:
            await self.report(found, now)
            logger.info(f"Bugsink: {found.subject} is reported")
            return
        open_alerts = await self.open_alerts()
        if found.key in open_alerts:
            await self.resolve(open_alerts[found.key])
            logger.info(f"Bugsink: {found.subject} is resolved")

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import typer
from loguru import logger

from retrospeedlab.lake.environment import secret
from retrospeedlab.lake.sources.http import client, get_json, sent

DATE_RANGE = "7day"
WEEK = timedelta(days=7)
REFERRER = {"name": "referrer", "type": "string", "label": "Referrer"}


@dataclass(slots=True, frozen=True)
class Report:
    name: str
    type: str
    description: str
    parameters: dict[str, Any]


REPORTS = (
    Report("Visits per UTM tag", "utm", "Visits per UTM source, campaign and content", {}),
    Report("Referrers", "insights", "Visits per referring site", {"fields": [REFERRER], "filters": []}),
)

app = typer.Typer()


def body(report: Report, website: str, now: datetime) -> dict[str, Any]:
    window = {"value": DATE_RANGE, "startDate": (now - WEEK).isoformat(), "endDate": now.isoformat()}
    return {
        "websiteId": website,
        "type": report.type,
        "name": report.name,
        "description": report.description,
        "parameters": {**report.parameters, "dateRange": window},
    }


def sync(session: httpx.Client, website: str, now: datetime) -> None:
    saved = {report["name"]: report["id"] for report in get_json(session, "/reports", {"websiteId": website})["data"]}
    for report in REPORTS:
        path = f"/reports/{saved[report.name]}" if report.name in saved else "/reports"
        sent(session, "POST", path, {}, body(report, website, now))
        logger.info("Saved the Umami report {}", report.name)


@app.command()
def main() -> None:
    with client(secret("UMAMI_API_BASE"), {}) as session:
        login = {"username": secret("UMAMI_USERNAME"), "password": secret("UMAMI_PASSWORD")}
        session.headers["Authorization"] = f"Bearer {sent(session, 'POST', '/auth/login', {}, login).json()['token']}"
        sync(session, secret("UMAMI_WEBSITE_ID"), datetime.now(UTC))


if __name__ == "__main__":
    app()

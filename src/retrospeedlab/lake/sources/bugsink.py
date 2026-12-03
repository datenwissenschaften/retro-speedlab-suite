import asyncio
from typing import Any

from retrospeedlab.bugsink import bugsink_client, every_page
from retrospeedlab.lake.sources.http import TIMEOUT_SECONDS
from retrospeedlab.lake.sources.number import Number
from retrospeedlab.lake.sources.settings import BugsinkSettings


async def projects_and_issues(settings: BugsinkSettings) -> tuple[list[dict[str, Any]], list[list[dict[str, Any]]]]:
    async with bugsink_client(settings.url, settings.token, TIMEOUT_SECONDS) as session:
        projects = await every_page(session, "/projects/", {})
        issues = [await every_page(session, "/issues/", {"project": project["id"]}) for project in projects]
    return projects, issues


def bugsink_numbers(settings: BugsinkSettings) -> list[Number]:
    projects, issues = asyncio.run(projects_and_issues(settings))
    resolved = sum(issue["is_resolved"] for listed in issues for issue in listed)
    total = sum(len(listed) for listed in issues)
    return [
        Number("projects", "Projects", len(projects), "", "reporting errors"),
        Number("open_issues", "Open issues", total - resolved, "", "now"),
        Number("resolved_issues", "Resolved issues", resolved, "", "all time"),
        Number("events", "Error events", sum(project["digested_event_count"] for project in projects), "", "all time"),
    ]

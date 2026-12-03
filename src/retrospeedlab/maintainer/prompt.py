import json
from pathlib import Path
from typing import Any

from retrospeedlab.maintainer.github import instructions, own_pulls, red_checks
from retrospeedlab.maintainer.ratings import SUITE_GAMES, rating_tasks
from retrospeedlab.maintainer.repos import Repo
from retrospeedlab.maintainer.settings import Settings

PROMPT_FILE = Path(__file__).with_name("PROMPT.md")
JSON_INDENT = 2


def quoted(items: list[Any]) -> str:
    return f"```json\n{json.dumps(items, indent=JSON_INDENT, ensure_ascii=True)}\n```"


def render(settings: Settings, repo: Repo, token: str, message: str | None, report: Path) -> str:
    asked = [{"request": message}] if message is not None else []
    return PROMPT_FILE.read_text(encoding="utf-8").format(
        path=repo.path,
        checks="\n".join(f"- `{check}`" for check in repo.checks),
        instructions=quoted([*asked, *instructions(token, repo.repository, settings.owner)]),
        proposals=quoted(
            [{"title": pull["title"], "url": pull["html_url"]} for pull in own_pulls(token, repo.repository)]
        ),
        ci=quoted(red_checks(token, repo.repository)),
        ratings=quoted(rating_tasks(settings.signals.api, repo.path / SUITE_GAMES)),
        report=report,
        minutes=settings.minutes,
        working=settings.signals.working,
        api=settings.signals.api,
        website=settings.signals.website,
    )

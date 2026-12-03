import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import httpx
from loguru import logger

from retrospeedlab.maintainer.articles.facts import facts_text, gathered
from retrospeedlab.maintainer.articles.weekly import Drafting, upload_draft
from retrospeedlab.maintainer.articles.writer import filled, titles_list
from retrospeedlab.maintainer.state import loaded, saved

PROMPT = Path(__file__).with_name("LAUNCH.md")
LAUNCHES_FILE = "launches.json"
GITHUB = "https://github.com/datenwissenschaften"
RAW = "https://raw.githubusercontent.com/datenwissenschaften"
NOT_PUBLIC = 404
TIMEOUT_SECONDS = 30.0


@dataclass(slots=True, frozen=True)
class Launch:
    name: str
    url: str
    readme: str
    earliest: date


# in this order, two a week from the Monday after the launch schedule was merged
LAUNCHES = (
    Launch("ops-gate", f"{GITHUB}/ops-gate", f"{RAW}/ops-gate/HEAD/README.md", date(2026, 12, 7)),
    Launch(
        "kanso-runner", f"{GITHUB}/kanso/tree/HEAD/runner", f"{RAW}/kanso/HEAD/runner/README.md", date(2026, 12, 10)
    ),
    Launch("knotbase", f"{GITHUB}/knotbase", f"{RAW}/knotbase/HEAD/README.md", date(2026, 12, 14)),
    Launch("repo-steward", f"{GITHUB}/repo-steward", f"{RAW}/repo-steward/HEAD/README.md", date(2026, 12, 17)),
    Launch(
        "experimentation-toolkit",
        f"{GITHUB}/experimentation-toolkit",
        f"{RAW}/experimentation-toolkit/HEAD/README.md",
        date(2026, 12, 21),
    ),
    Launch(
        "agentic-data-analyst",
        f"{GITHUB}/agentic-data-analyst",
        f"{RAW}/agentic-data-analyst/HEAD/README.md",
        date(2026, 12, 24),
    ),
)

Readme = Callable[[Launch], str | None]
Write = Callable[[Launch, str], str]


# GitHub serves no README of a private or missing repository
def public_readme(launch: Launch) -> str | None:
    response = httpx.get(launch.readme, timeout=TIMEOUT_SECONDS)
    if response.status_code == NOT_PUBLIC:
        return None
    return response.raise_for_status().text


def next_launch(launched: list[str], today: date, readme: Readme) -> tuple[Launch, str] | None:
    for launch in LAUNCHES:
        if launch.name in launched or launch.earliest > today:
            continue
        if (text := readme(launch)) is not None:
            return launch, text
        logger.info(f"The {launch.name} launch waits: its repository is not public yet")
    return None


def launch_next(folder: Path, today: date, readme: Readme, write: Write) -> None:
    path = folder / LAUNCHES_FILE
    launched = loaded(path, lambda document: [str(name) for name in document], list[str]())
    found = next_launch(launched, today, readme)
    if found is None:
        logger.info("No open-source launch is due")
        return
    launch, text = found
    slug = write(launch, text)
    folder.mkdir(parents=True, exist_ok=True)
    saved(path, json.dumps([*launched, launch.name]))
    logger.success(f"The {launch.name} launch article {slug} waits for the critic")


def launch_prompt(launch: Launch, readme: str, published: list[str], facts: str) -> str:
    titles = titles_list(published)
    return filled(
        PROMPT, {"name": launch.name, "url": launch.url, "published": titles, "readme": readme, "facts": facts}
    )


def draft_launch(drafting: Drafting, launch: Launch, readme: str) -> str:
    facts = gathered(drafting.settings.signals.api, drafting.settings.articles.facts)
    request = launch_prompt(launch, readme, drafting.api.titles(), facts_text(facts))
    return upload_draft(drafting, request, facts, readme)

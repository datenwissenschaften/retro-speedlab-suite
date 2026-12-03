import json
import os
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from pathlib import Path

import sentry_sdk
from loguru import logger
from sentry_sdk.integrations.loguru import LoguruIntegration
from sentry_sdk.scrubber import EventScrubber
from sentry_sdk.types import Event

from retrospeedlab.addresses import API_URL, WWW_URL

GITHUB_TOKEN = "GITHUB_TOKEN"
BUGSINK_TOKEN = "BUGSINK_API_TOKEN"
BUGSINK_API = "BUGSINK_API_BASE"
BUGSINK_TEAM = "BUGSINK_TEAM_ID"
UPLOAD_KEY = "UPLOAD_API_KEY"
DISCORD_TOKEN = "DISCORD_BOT_TOKEN"
DISCORD_CHANNEL = "DISCORD_MAINTAINER_CHANNEL"
DISCORD_PROMOTION_CHANNEL = "DISCORD_PROMOTION_CHANNEL"
DISCORD_OWNER = "DISCORD_OWNER_ID"
CODEX_HOME = "CODEX_HOME"
DSN_VARIABLE = "BUGSINK_DSN"
EVENT_FORMAT = "{name}:{function} - {message}"
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|DSN|JWT|DATABASE_URL", re.IGNORECASE)
SHORTEST_SECRET = 8
FILTERED = "[Filtered]"
LOG_LEVEL = "INFO"
MODEL = "opus"
SUMMARY_MODEL = "haiku"
SESSION_MINUTES = 90
POLL_SECONDS = 30
WORKSPACE = Path("/workspace")
SEARCH_WORKING = Path("/signals/working")
GITHUB_OWNER = "datenwissenschaften"
GIT_NAME = "Speedlab maintainer"
GIT_EMAIL = "maintainer@retrospeedlab.com"
LAB_STARTS = (time(1, 35),)
LAB_MINUTES = 45
ARTICLE_MODEL = "sonnet"
ARTICLE_MINUTES = 20
ARTICLE_HISTORY_DAYS = 30
ARTICLE_RENEW_DAYS = 7
ARTICLE_FACTS = (
    "lakehouse/platform",
    "lakehouse/insights",
    "lakehouse/bandit",
    "lakehouse/experiments",
    "lakehouse/lab-traces",
    "lakehouse/verification",
    "lakehouse/engagement",
    "lakehouse/promotion",
    "games",
    "lab-runs",
)
LOG_FORMAT = "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>"


@dataclass(slots=True, frozen=True)
class GitIdentity:
    name: str
    email: str

    def environment(self) -> dict[str, str]:
        return {
            "GIT_AUTHOR_NAME": self.name,
            "GIT_AUTHOR_EMAIL": self.email,
            "GIT_COMMITTER_NAME": self.name,
            "GIT_COMMITTER_EMAIL": self.email,
        }


@dataclass(slots=True, frozen=True)
class Signals:
    working: Path
    api: str
    website: str


@dataclass(slots=True, frozen=True)
class BugsinkSettings:
    api: str
    team: str


@dataclass(slots=True, frozen=True)
class LabWindows:
    starts: tuple[time, ...]
    minutes: int

    def blocks(self, now: datetime) -> bool:
        length = timedelta(minutes=self.minutes)
        return any(since_last(start, now) < length for start in self.starts)


def since_last(start: time, now: datetime) -> timedelta:
    return (now - now.replace(hour=start.hour, minute=start.minute, second=0, microsecond=0)) % timedelta(days=1)


@dataclass(slots=True, frozen=True)
class ArticleSettings:
    model: str
    minutes: int
    history_days: int
    renew_days: int
    facts: tuple[str, ...]


@dataclass(slots=True, frozen=True)
class Settings:
    log_level: str
    model: str
    summary_model: str
    minutes: int
    poll_seconds: int
    workspace: Path
    owner: str
    git: GitIdentity
    signals: Signals
    bugsink: BugsinkSettings
    lab: LabWindows
    articles: ArticleSettings


def load_settings() -> Settings:
    return Settings(
        log_level=LOG_LEVEL,
        model=MODEL,
        summary_model=SUMMARY_MODEL,
        minutes=SESSION_MINUTES,
        poll_seconds=POLL_SECONDS,
        workspace=WORKSPACE,
        owner=GITHUB_OWNER,
        git=GitIdentity(name=GIT_NAME, email=GIT_EMAIL),
        signals=Signals(working=SEARCH_WORKING, api=API_URL, website=WWW_URL),
        bugsink=BugsinkSettings(api=secret(BUGSINK_API), team=secret(BUGSINK_TEAM)),
        lab=LabWindows(starts=LAB_STARTS, minutes=LAB_MINUTES),
        articles=ArticleSettings(
            model=ARTICLE_MODEL,
            minutes=ARTICLE_MINUTES,
            history_days=ARTICLE_HISTORY_DAYS,
            renew_days=ARTICLE_RENEW_DAYS,
            facts=ARTICLE_FACTS,
        ),
    )


def setup_logging(level: str, log_file: Path) -> None:
    logger.remove()
    logger.add(sys.stderr, format=LOG_FORMAT, level=level)
    logger.add(log_file, format=LOG_FORMAT, level=level)
    if DSN_VARIABLE in os.environ:
        loguru = LoguruIntegration(event_format=EVENT_FORMAT, breadcrumb_format=EVENT_FORMAT)
        secrets = secret_values(os.environ)
        sentry_sdk.init(
            dsn=os.environ[DSN_VARIABLE],
            integrations=[loguru],
            traces_sample_rate=0,
            include_local_variables=False,
            event_scrubber=EventScrubber(recursive=True),
            before_send=lambda event, hint: scrubbed(event, secrets),
        )


def secret_values(environment: Mapping[str, str]) -> list[str]:
    return [value for name, value in environment.items() if SECRET_NAME.search(name) and len(value) >= SHORTEST_SECRET]


def scrubbed(event: Event, secrets: list[str]) -> Event:
    text = json.dumps(event)
    for secret in secrets:
        text = text.replace(json.dumps(secret)[1:-1], FILTERED)
    return json.loads(text)


def redacted(text: str) -> str:
    for value in secret_values(os.environ):
        text = text.replace(value, FILTERED)
    return text


def secret(name: str) -> str:
    if name not in os.environ:
        raise RuntimeError(f"{name} is not set")
    return os.environ[name]

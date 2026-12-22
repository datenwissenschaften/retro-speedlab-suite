from dataclasses import dataclass
from pathlib import Path

WORKSPACE = Path("/workspace")
LOGS = WORKSPACE / "logs"
FOLDER = WORKSPACE / "articles"
MIRROR = WORKSPACE / "mirrors" / "articles-suite.git"
# claude-as-agent runs as the agent user, which owns this folder
SESSION_DIR = WORKSPACE / "agent"
LOG_LEVEL = "INFO"
POLL_SECONDS = 30
GITHUB_TOKEN = "GITHUB_TOKEN"
UPLOAD_KEY = "UPLOAD_API_KEY"
# the owner's Discord channel, which repo-steward reads too
DISCORD_TOKEN = "DISCORD_BOT_TOKEN"
OWNER_CHANNEL = "DISCORD_STEWARD_CHANNEL"
OWNER_ID = "DISCORD_OWNER_ID"


@dataclass(slots=True, frozen=True)
class ArticleSettings:
    model: str
    minutes: int
    history_days: int
    renew_days: int
    facts: tuple[str, ...]


ARTICLES = ArticleSettings(
    model="sonnet",
    minutes=20,
    history_days=30,
    renew_days=7,
    facts=(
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
    ),
)

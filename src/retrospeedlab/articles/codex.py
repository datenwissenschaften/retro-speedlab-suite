import re
import subprocess
from datetime import UTC, datetime, timedelta

from repo_steward.environment import secret
from repo_steward.limits import UsageLimit, paused

CODEX = "Codex"
CODEX_HOME = "CODEX_HOME"
SIGNED_IN = ("codex", "login", "status")
SIGN_IN = (
    "Codex is not signed in, so the article gets no cover. Sign in once with the owner's ChatGPT account: "
    'ssh -t "$RUNNER_DOKKU" run retro-speedlab-maintainer codex login --device-auth'
)
READ_ONLY = ("exec", "--ephemeral", "--ignore-user-config", "--sandbox", "read-only", "--color", "never")
LIMIT_TAIL = 2000
LIMIT = re.compile(r"hit your usage limit", re.IGNORECASE)
RESET = re.compile(r"try again at (?P<when>[^\n]+?)\.?\s*$", re.IGNORECASE | re.MULTILINE)
ORDINAL = re.compile(r"(?<=\d)(st|nd|rd|th)\b")
DATE = "%b %d, %Y %I:%M %p"
TIME = "%I:%M %p"


# the articles' Codex signs in apart from the agent's, under CODEX_HOME
def environment() -> dict[str, str]:
    return {name: secret(name) for name in ("PATH", "HOME", CODEX_HOME)}


def require_sign_in() -> None:
    if subprocess.run(SIGNED_IN, capture_output=True, env=environment()).returncode != 0:
        raise RuntimeError(SIGN_IN)


def reset_of(text: str, now: datetime) -> datetime | None:
    if (found := RESET.search(text)) is None:
        return None
    when = ORDINAL.sub("", found["when"]).strip()
    for shape in (DATE, TIME):
        try:
            parsed = datetime.strptime(when, shape)
        except ValueError:
            continue
        if shape == DATE:
            return parsed.replace(tzinfo=UTC)
        moment = now.replace(hour=parsed.hour, minute=parsed.minute, second=0, microsecond=0)
        return moment if moment > now else moment + timedelta(days=1)
    return None


def usage_limit(text: str, now: datetime) -> UsageLimit | None:
    return UsageLimit(CODEX, paused(reset_of(text, now), now)) if LIMIT.search(text) else None

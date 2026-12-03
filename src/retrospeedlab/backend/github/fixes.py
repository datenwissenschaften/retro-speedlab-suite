import re

from loguru import logger

from ..alerts.bugsink import BugsinkAlerts
from .payload import Payload

CLOSED = "closed"
FIXED = re.compile(r"^Bugsink: (\S+)$", re.MULTILINE)


def fixed_issues(payload: Payload) -> list[str]:
    pull = payload["pull_request"]
    if payload["action"] != CLOSED or not pull["merged"] or pull["body"] is None:
        return []
    return FIXED.findall(pull["body"])


async def resolve_fixed(bugsink: BugsinkAlerts, payload: Payload) -> None:
    for issue in fixed_issues(payload):
        await bugsink.resolve_fixed(issue, payload["pull_request"]["html_url"])
        logger.info(f"GitHub: Bugsink issue {issue} is resolved by its merged fix")

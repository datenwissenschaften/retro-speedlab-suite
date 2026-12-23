import asyncio
import hashlib
import re
import threading
import tomllib
from typing import Any

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from loguru import logger
from ops_gate.approval import sign_table
from ops_gate.table import Table, checked_table
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import SUITE_REPOSITORY

from ..config import GITHUB_TOKEN, OPS_SIGNING_KEY, OWNER
from ..discord.owner import tell
from .model import OpsApproval, OpsWidening
from .widening import widenings

API_URL = "https://api.github.com"
TABLE_PATH = "deploy/ops/verbs.toml"
RAW = "application/vnd.github.raw+json"
COMMIT = re.compile(r"[0-9a-f]{40}")
ON_MAIN = ("ahead", "identical")
# The gates refuse approvals lasting over 900 seconds; a minute less leaves room for clock skew
APPROVAL_SECONDS = 840
TIMEOUT_SECONDS = 2.0
# the purpose of deploy/ops/verbs.toml, which the gates check every signature against
PURPOSE = "retro-speedlab-ops"
SIGN_COMMAND = "sign-ops-table"
NOTHING_SIGNED = "no ops table was signed before"
# the command leads, since Discord cuts a long message at its end
ASK_OWNER = (
    "🔐 /{command} commit:{commit} lets the gates run it; until then they keep the last signed table. {widening}"
)
# one backend process: each signature is compared with the one signed before it, never with the same as another
SIGNING = threading.Lock()
# the maintainer's reach: a table may add or change verbs over these, and only a change of this module widens them
REACH: dict[str, Any] = {
    "user": "maintainer-ops",
    "purpose": PURPOSE,
    "hosts": ["mado", "kura"],
    "programs": [
        "/usr/bin/df",
        "/usr/bin/docker",
        "/usr/bin/dokku",
        "/usr/bin/du",
        "/usr/bin/journalctl",
        "/usr/bin/sha256sum",
    ],
    "apps": {
        "list": ["/usr/bin/dokku", "apps:list"],
        "header": "=====>",
        "pattern": "(retro-speedlab-[a-z0-9-]+|bugs|tracking|uptime)",
        "never": ["retro-speedlab-maintainer"],
        "guarded": ["bugs", "retro-speedlab-experiments-postgres"],
    },
}


def signing_key() -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(OPS_SIGNING_KEY))


def merged_table(commit: str) -> tuple[str, str]:
    if not COMMIT.fullmatch(commit):
        raise ValueError(f"{commit} is not a commit")
    headers = {"Authorization": f"Bearer {GITHUB_TOKEN}", "Accept": "application/vnd.github+json"}
    with httpx.Client(base_url=API_URL, headers=headers, timeout=TIMEOUT_SECONDS) as github:
        compared = github.get(f"/repos/{SUITE_REPOSITORY}/compare/{commit}...main").raise_for_status().json()
        if compared["status"] not in ON_MAIN:
            raise ValueError(f"{commit} is not on main of {SUITE_REPOSITORY}")
        table = github.get(
            f"/repos/{SUITE_REPOSITORY}/contents/{TABLE_PATH}", params={"ref": commit}, headers={"Accept": RAW}
        )
    return commit, table.raise_for_status().text


def digest_of(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class Widening(ValueError):
    def __init__(self, commit: str, last: str, table: str, wider: list[str]) -> None:
        super().__init__(
            f"the table of {commit} widens the maintainer's powers, so only the owner signs it: {'; '.join(wider)}"
        )
        self.commit = commit
        # the owner is asked again when the same table widens a different last signed one
        self.asked = digest_of(f"{last} {digest_of(table)}")


# a backend deployed after the merge may hold the reach the table names, so the steward asks again later
class ReachChanged(ValueError):
    def __init__(self, commit: str, changed: list[str]) -> None:
        super().__init__(f"the table of {commit} changes {', '.join(changed)}, which only a change of the backend may")


def widened(table: dict[str, Any]) -> list[str]:
    return [key for key, kept in REACH.items() if key not in table or table[key] != kept]


def refuse_wider(session: Session, commit: str, table: str, parsed: Table) -> None:
    last = session.scalars(select(OpsApproval).order_by(OpsApproval.id.desc())).first()
    if last is None:
        raise Widening(commit, NOTHING_SIGNED, table, [NOTHING_SIGNED])
    if wider := widenings(tomllib.loads(last.table), parsed):
        raise Widening(commit, last.digest, table, wider)


# the steward signs only what widens nothing; the owner signs anything that keeps the reach
def signed_table(session: Session, commit: str, now: int, by_owner: bool) -> list[OpsApproval]:
    valid = select(OpsApproval).where(OpsApproval.commit == commit, OpsApproval.expiry > now)
    if session.scalars(valid).first() is not None:
        return []
    commit, table = merged_table(commit)
    parsed = checked_table(tomllib.loads(table))
    if changed := widened(parsed):
        raise ReachChanged(commit, changed)
    if not by_owner:
        refuse_wider(session, commit, table, parsed)
    key = signing_key()
    approvals = [
        OpsApproval(**sign_table(key, PURPOSE, host, commit, table, now + APPROVAL_SECONDS)) for host in parsed["hosts"]
    ]
    session.add_all(approvals)
    return approvals


def ask_owner(session: Session, widening: Widening) -> None:
    if session.get(OpsWidening, widening.asked) is not None:
        return
    text = ASK_OWNER.format(command=SIGN_COMMAND, commit=widening.commit, widening=widening)
    if OWNER is None:
        logger.error(f"Maintainer: the owner's channel is off, so only the log asks the owner: {text}")
        return
    try:
        asyncio.run(tell(OWNER, text, mention=True))
    except httpx.HTTPError as error:
        logger.error(f"Maintainer: the owner did not hear about the wider ops table, the next ask retries: {error!r}")
        return
    session.add(OpsWidening(digest=widening.asked))
    session.commit()

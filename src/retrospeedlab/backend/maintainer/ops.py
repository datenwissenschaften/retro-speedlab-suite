import asyncio
import hashlib
import re
import secrets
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
from ..discord.owner import told
from ..discord.post import delete_message, post_message
from .model import OpsApproval, OpsAsk
from .widening import NEW, Widened, by_kind, new_verb, widenings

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
SHORT_COMMIT = 7
NOTHING_SIGNED = "no ops table was signed before"
# a headline, a line a kind of widening, then what happens until the owner presses Sign
ASK_OWNER = "🔐 New server permissions need your signature\n{lines}\n{until}"
UNTIL = "Until you sign, the servers keep the last signed table. [{short}](<{url}>)"
COMMIT_URL = "https://github.com/{repository}/commit/{commit}"
# the table's own words fill the ask, so its lines are bounded: the commit link always fits Discord's 2000 characters
LONGEST_LINE = 150
MOST_LINES = 10
MORE = "…and {count} more lines, see the commit"
# one nonce an ask, which the retries of its post share: Discord answers a retry with the first post, so a timeout
# never mentions the owner twice, and a later ask of the same table is a fresh mention
# shortcut: a post Discord takes but never answers, through all its retries, gets a second mention at the next ask,
# whose first button only says the ask is closed; store the nonce before posting if that ever happens
NONCE_BYTES = 12
SIGN_LABEL = "Sign"
SUCCESS_STYLE = 3
# the Sign button the backend's Discord client answers; its custom id is the command's name
SIGN_BUTTON = {
    "type": 1,
    "components": [{"type": 2, "style": SUCCESS_STYLE, "label": SIGN_LABEL, "custom_id": SIGN_COMMAND}],
}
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
        "/usr/bin/systemctl",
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
    def __init__(self, commit: str, last: str, table: str, wider: list[Widened]) -> None:
        kinds = "; ".join(f"{kind.lower()} {', '.join(names)}" for kind, names in by_kind(wider).items())
        super().__init__(f"the table of {commit[:SHORT_COMMIT]} waits for the owner's signature, as it widens: {kinds}")
        self.commit = commit
        self.wider = wider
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
    # the first table widens every verb
    if last is None:
        raise Widening(
            commit, NOTHING_SIGNED, table, [new_verb(verb, entry) for verb, entry in parsed["verbs"].items()]
        )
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


# a new verb gets a line of its own with what it does; the other kinds name theirs on one line
def asked_lines(wider: list[Widened]) -> list[str]:
    new = [f"{NEW}: {widened.name}, {widened.about}" for widened in wider if widened.kind == NEW]
    return new + [f"{kind}: {', '.join(names)}" for kind, names in by_kind(wider).items() if kind != NEW]


def clipped(line: str) -> str:
    return line if len(line) <= LONGEST_LINE else f"{line[: LONGEST_LINE - 1]}…"


def asked_text(widening: Widening) -> str:
    url = COMMIT_URL.format(repository=SUITE_REPOSITORY, commit=widening.commit)
    until = UNTIL.format(short=widening.commit[:SHORT_COMMIT], url=url)
    lines = [clipped(line) for line in asked_lines(widening.wider)]
    if len(lines) > MOST_LINES:
        lines = [*lines[: MOST_LINES - 1], MORE.format(count=len(lines) - MOST_LINES + 1)]
    return ASK_OWNER.format(lines="\n".join(lines), until=until)


# an open ask is obsolete once a table is signed or a newer ask posts; its row goes in the caller's commit, so its
# button dies with that signature or that ask, even when Discord keeps the message
def closed_asks(session: Session) -> list[str]:
    asks = session.scalars(select(OpsAsk)).all()
    for ask in asks:
        session.delete(ask)
    return [ask.message for ask in asks]


def discarded(messages: list[str]) -> None:
    if OWNER is None:
        return
    for message in messages:
        try:
            asyncio.run(delete_message(OWNER.token, OWNER.channel, message))
        except httpx.HTTPError as error:
            logger.error(f"Maintainer: the closed ask {message} stays in the owner's channel: {error!r}")


def ask_owner(session: Session, widening: Widening) -> None:
    if session.scalars(select(OpsAsk).where(OpsAsk.asked == widening.asked)).first() is not None:
        return
    text = asked_text(widening)
    if OWNER is None:
        logger.error(f"Maintainer: the owner's channel is off, so only the log asks the owner: {text}")
        return
    try:
        nonce = {"nonce": secrets.token_hex(NONCE_BYTES), "enforce_nonce": True}
        body = {**told(OWNER, text, mention=True), "components": [SIGN_BUTTON], **nonce}
        message = asyncio.run(post_message(OWNER.token, OWNER.channel, body, None))
    except httpx.HTTPError as error:
        logger.error(f"Maintainer: the owner did not hear about the wider ops table, the next ask retries: {error!r}")
        return
    # the older ask goes only once its replacement is posted, so the owner always has a button
    closed = closed_asks(session)
    session.add(OpsAsk(message=message, commit=widening.commit, asked=widening.asked))
    session.commit()
    discarded(closed)

import re
import tomllib
from typing import Any

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from ops_gate.approval import sign_table
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import SUITE_REPOSITORY

from ..config import GITHUB_TOKEN, OPS_SIGNING_KEY
from .model import OpsApproval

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
        "pattern": "[a-z0-9-]+",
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


def widened(table: dict[str, Any]) -> list[str]:
    return [key for key, kept in REACH.items() if key not in table or table[key] != kept]


def signed_table(session: Session, commit: str, now: int) -> list[OpsApproval]:
    valid = select(OpsApproval).where(OpsApproval.commit == commit, OpsApproval.expiry > now)
    if session.scalars(valid).first() is not None:
        return []
    commit, table = merged_table(commit)
    parsed = tomllib.loads(table)
    if changed := widened(parsed):
        raise ValueError(f"the table of {commit} changes {', '.join(changed)}, which only a change of the backend may")
    key = signing_key()
    approvals = [
        OpsApproval(**sign_table(key, PURPOSE, host, commit, table, now + APPROVAL_SECONDS)) for host in parsed["hosts"]
    ]
    session.add_all(approvals)
    return approvals

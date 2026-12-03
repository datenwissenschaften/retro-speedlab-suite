import re
import tomllib

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from ops_gate.approval import TOKEN, sign_run, sign_table
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import SUITE_REPOSITORY

from ..config import GITHUB_TOKEN, OPS_SIGNING_KEY
from .model import OpsApproval, OpsDenial, OpsProposal, OpsRunApproval

API_URL = "https://api.github.com"
TABLE_PATH = "deploy/ops/verbs.toml"
RAW = "application/vnd.github.raw+json"
ENABLE = "enable_"
APPROVE = "approve_"
DENY = "deny_"
COMMIT = re.compile(r"[0-9a-f]{16}")
PROPOSAL = re.compile(r"[0-9a-f]{8}")
ON_MAIN = ("ahead", "identical")
# The gates refuse approvals lasting over 900 seconds; a minute less leaves room for clock skew
APPROVAL_SECONDS = 840
TIMEOUT_SECONDS = 2.0
# the purpose of deploy/ops/verbs.toml, which the gates check every signature against
PURPOSE = "retro-speedlab-ops"


def signing_key() -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(OPS_SIGNING_KEY))


def merged_table(prefix: str) -> tuple[str, str]:
    if not COMMIT.fullmatch(prefix):
        raise ValueError(f"{prefix} is not a commit")
    headers = {"Authorization": f"Bearer {GITHUB_TOKEN}", "Accept": "application/vnd.github+json"}
    with httpx.Client(base_url=API_URL, headers=headers, timeout=TIMEOUT_SECONDS) as github:
        compared = github.get(f"/repos/{SUITE_REPOSITORY}/compare/{prefix}...main").raise_for_status().json()
        if compared["status"] not in ON_MAIN:
            raise ValueError(f"{prefix} is not on main of {SUITE_REPOSITORY}")
        commit = compared["base_commit"]["sha"]
        table = github.get(
            f"/repos/{SUITE_REPOSITORY}/contents/{TABLE_PATH}", params={"ref": commit}, headers={"Accept": RAW}
        )
    return commit, table.raise_for_status().text


def approvals(prefix: str, now: int) -> list[OpsApproval]:
    commit, table = merged_table(prefix)
    key = signing_key()
    return [
        OpsApproval(**sign_table(key, PURPOSE, host, commit, table, now + APPROVAL_SECONDS))
        for host in tomllib.loads(table)["hosts"]
    ]


def refuse_decided(session: Session, proposal: str) -> None:
    if session.scalars(select(OpsRunApproval).where(OpsRunApproval.proposal == proposal)).one_or_none() is not None:
        raise ValueError(f"{proposal} is approved already")
    if session.scalars(select(OpsDenial).where(OpsDenial.proposal == proposal)).one_or_none() is not None:
        raise ValueError(f"{proposal} is denied")


def run_approval(session: Session, proposal: str, now: int) -> str:
    proposed = session.scalars(select(OpsProposal).where(OpsProposal.proposal == proposal)).one_or_none()
    if proposed is None:
        raise ValueError(f"{proposal} was never proposed")
    refuse_decided(session, proposal)
    words = tuple(proposed.words.split(" "))
    token = sign_run(signing_key(), PURPOSE, proposed.host, words, now + APPROVAL_SECONDS)
    signed = TOKEN.fullmatch(token)
    if signed is None:
        raise ValueError(f"ops-gate signed a malformed approval {token}")
    session.add(OpsRunApproval(proposal=proposal, expiry=int(signed[1]), nonce=signed[2], signature=signed[3]))
    return f"Approved `{proposed.words}` on {proposed.host}; it runs once within 14 minutes."


def denial(session: Session, proposal: str) -> str:
    if not PROPOSAL.fullmatch(proposal):
        raise ValueError(f"{proposal} is not a proposal")
    refuse_decided(session, proposal)
    session.add(OpsDenial(proposal=proposal))
    return f"Denied {proposal}: the backend never signs it."


def owner_decided(session: Session, component: str, now: int) -> str:
    if component.startswith(DENY):
        return denial(session, component.removeprefix(DENY))
    if component.startswith(APPROVE):
        return run_approval(session, component.removeprefix(APPROVE), now)
    prefix = component.removeprefix(ENABLE)
    valid = select(OpsApproval).where(OpsApproval.commit.startswith(prefix), OpsApproval.expiry > now)
    if session.scalars(valid).first() is not None:
        raise ValueError(f"{prefix} is signed already")
    signed = approvals(prefix, now)
    session.add_all(signed)
    return f"Signed that ops table for {', '.join(approval.host for approval in signed)}."

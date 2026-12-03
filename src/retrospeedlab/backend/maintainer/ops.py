import hashlib
import re
import secrets
import tomllib

import httpx
from nacl.signing import SigningKey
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
NONCE_BYTES = 16
TIMEOUT_SECONDS = 2.0
PURPOSE = "retro-speedlab-ops-enable"
RUN_PURPOSE = "retro-speedlab-ops-run"


def signed_message(host: str, commit: str, digest: str, expiry: int, nonce: str) -> bytes:
    return "\n".join([PURPOSE, host, commit, digest, str(expiry), nonce]).encode()


def run_message(host: str, words: list[str], expiry: int, nonce: str) -> bytes:
    return "\n".join([RUN_PURPOSE, host, *words, str(expiry), nonce]).encode()


def signing_key() -> SigningKey:
    return SigningKey(bytes.fromhex(OPS_SIGNING_KEY))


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
    digest = hashlib.sha256(table.encode()).hexdigest()
    key = signing_key()
    found: list[OpsApproval] = []
    for host in tomllib.loads(table)["hosts"]:
        nonce, expiry = secrets.token_hex(NONCE_BYTES), now + APPROVAL_SECONDS
        signature = key.sign(signed_message(host, commit, digest, expiry, nonce)).signature.hex()
        found.append(
            OpsApproval(
                host=host, commit=commit, digest=digest, expiry=expiry, nonce=nonce, signature=signature, table=table
            )
        )
    return found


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
    nonce, expiry = secrets.token_hex(NONCE_BYTES), now + APPROVAL_SECONDS
    signed = signing_key().sign(run_message(proposed.host, proposed.words.split(" "), expiry, nonce))
    session.add(OpsRunApproval(proposal=proposal, expiry=expiry, nonce=nonce, signature=signed.signature.hex()))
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

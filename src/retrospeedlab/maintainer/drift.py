import hashlib
import re
import tomllib
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from loguru import logger

from retrospeedlab.maintainer.enablings import GATE_TABLE, Enablings, enabling
from retrospeedlab.maintainer.github import file_at, head_commit, path_commits
from retrospeedlab.maintainer.inbox import Inbox
from retrospeedlab.maintainer.interface.components import note
from retrospeedlab.maintainer.ops import TABLE_PATH, Ops
from retrospeedlab.maintainer.proposals import ENABLE, Proposals
from retrospeedlab.maintainer.repos import SUITE

DIGEST = re.compile(r"\b[0-9a-f]{64}\b")
RETRY_AFTER = timedelta(minutes=10)
DRIFT_NOTE = "🖥️ The ops table on main ({commit}) is not the one {hosts} run yet: {verbs}"


def digest_of(table: str) -> str:
    return hashlib.sha256(table.encode()).hexdigest()


class Drift:
    def __init__(self, token: str, ops: Ops, proposals: Proposals, enablings: Enablings, inbox: Inbox) -> None:
        self.token = token
        self.ops = ops
        self.proposals = proposals
        self.enablings = enablings
        self.inbox = inbox
        self.due: datetime | None = datetime.now(UTC)

    def poll(self) -> None:
        now = datetime.now(UTC)
        if self.due is None or now < self.due:
            return
        self.due = now + RETRY_AFTER
        commit = head_commit(self.token, SUITE)
        table = file_at(self.token, SUITE, TABLE_PATH, commit)
        if table is None:
            raise RuntimeError(f"{SUITE} has no {TABLE_PATH} on main")
        running = {host: self.running(host) for host in tomllib.loads(table)["hosts"]}
        if None in running.values():
            return
        self.due = None
        stale = [host for host, digest in running.items() if digest != digest_of(table)]
        if stale and digest_of(table) not in self.pending():
            self.propose(commit, table, running[stale[0]], stale)

    def running(self, host: str) -> str | None:
        code, output = self.ops.call(host, GATE_TABLE)
        found = DIGEST.search(output)
        return found[0] if code == 0 and found is not None else None

    def pending(self) -> set[str]:
        proposed = {proposal.words[2] for proposal in self.proposals.all() if proposal.words[0] == ENABLE}
        return proposed | {watched.digest for watched in self.enablings.watched}

    def version(self, digest: str | None) -> str | None:
        for commit in path_commits(self.token, SUITE, TABLE_PATH):
            table = file_at(self.token, SUITE, TABLE_PATH, commit)
            if table is not None and digest_of(table) == digest:
                return table
        return None

    def propose(self, commit: str, table: str, old: str | None, stale: list[str]) -> None:
        proposal = enabling("", commit, self.version(old), table)
        if proposal is None:
            return
        text = DRIFT_NOTE.format(commit=commit[:7], hosts=", ".join(stale), verbs=proposal.reason)
        message = self.inbox.channel.send(note(text))
        self.inbox.threads.open(message, text, False)
        self.proposals.add(replace(proposal, thread=message))
        logger.info(f"The ops table of {commit[:7]} waits for the owner's Enable on {', '.join(stale)}")

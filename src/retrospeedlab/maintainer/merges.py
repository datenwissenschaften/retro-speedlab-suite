from datetime import UTC, datetime, timedelta
from typing import Any

from loguru import logger

from retrospeedlab.maintainer.enablings import NEEDS_ENABLE, enabling
from retrospeedlab.maintainer.github import (
    CI_FAILED,
    CI_PASSED,
    ci_state,
    close_pull,
    delete_branch,
    failure_logs,
    file_at,
    merge,
    own_pulls,
    pull_files,
    workflow_runs,
)
from retrospeedlab.maintainer.inbox import Inbox
from retrospeedlab.maintainer.interface.histories import PULL_URL, Histories
from retrospeedlab.maintainer.interface.lifecycle import BUGSINK_CONFIRMS, MERGED_NOTE, RED_NOTE
from retrospeedlab.maintainer.ops import TABLE_PATH
from retrospeedlab.maintainer.proposals import Proposals
from retrospeedlab.maintainer.reviews import APPROVED, REVIEWERS
from retrospeedlab.maintainer.settings import LabWindows

CHECK_EVERY = timedelta(minutes=2)
OWNER_PATHS = (
    ".github/",
    "deploy/",
    "src/retrospeedlab/maintainer/",
    "src/retrospeedlab/backend/maintainer/",
    ".agents/",
    ".claude/",
    "AGENTS.md",
    "CLAUDE.md",
)
OWNER_MERGE_NOTE = "🧑 {url} needs the owner's merge: it changes {paths}"
WORK_AGAIN = """

The pull request {url} of this work failed CI: {runs}. Fix it. When the failure has nothing to do with the change,
for example a test run out of memory or a broken workflow, fix the tests or the CI setup instead.

The failed steps of its jobs:

{logs}"""


def failures(runs: list[dict[str, Any]]) -> str:
    return "; ".join(f"{run['name']} {run['html_url']}" for run in runs if run["conclusion"] == "failure")


class Merges:
    def __init__(
        self,
        inbox: Inbox,
        histories: Histories,
        repository: str,
        lab: LabWindows,
        token: str,
        proposals: Proposals,
    ) -> None:
        self.inbox = inbox
        self.proposals = proposals
        self.histories = histories
        self.repository = repository
        self.lab = lab
        self.token = token
        self.due = datetime.now(UTC)
        self.failed: set[str] = set()
        self.unreviewed: set[str] = set()
        self.held: set[str] = set()

    def poll(self) -> None:
        now = datetime.now(UTC)
        if now < self.due:
            return
        self.due = now + CHECK_EVERY
        threads = self.threads()
        for pull in own_pulls(self.token, self.repository):
            self.check(self.repository, pull, threads[pull["html_url"]] if pull["html_url"] in threads else None, now)

    def threads(self) -> dict[str, str]:
        return {
            f"https://github.com/{repository}/pull/{number}": thread
            for thread in self.inbox.threads.known
            for said in self.histories.of(thread)
            for repository, number in PULL_URL.findall(said.text)
        }

    def check(self, repository: str, pull: dict[str, Any], thread: str | None, now: datetime) -> None:
        runs = workflow_runs(self.token, repository, pull["head"]["sha"])
        state = ci_state(runs)
        if state == CI_FAILED:
            self.work_again(repository, pull, runs, thread)
            return
        if (
            state != CI_PASSED
            or not self.approved(pull)
            or self.lab.blocks(now)
            or self.owners(repository, pull, thread)
        ):
            return
        if (merged := merge(self.token, repository, pull)) is None:
            return
        delete_branch(self.token, repository, pull["head"]["ref"])
        logger.success(f"{pull['html_url']} merged after its CI passed")
        if thread is None:
            return
        waits = BUGSINK_CONFIRMS if self.inbox.threads.known[thread].alert else ""
        self.inbox.threads.note(thread, MERGED_NOTE.format(url=pull["html_url"]) + waits)
        before, after = (file_at(self.token, repository, TABLE_PATH, ref) for ref in (pull["base"]["sha"], merged))
        if (proposal := enabling(thread, merged, before, after)) is not None:
            self.proposals.add(proposal)
            self.inbox.threads.note(thread, NEEDS_ENABLE.format(verbs=proposal.reason, hosts=proposal.host))

    def approved(self, pull: dict[str, Any]) -> bool:
        approvals = (APPROVED.format(reviewer=reviewer, commit=pull["head"]["sha"]) for reviewer in REVIEWERS)
        if pull["body"] is not None and any(approval in pull["body"] for approval in approvals):
            return True
        if pull["html_url"] not in self.unreviewed:
            self.unreviewed.add(pull["html_url"])
            logger.info(f"{pull['html_url']} is not merged: no review approved its head {pull['head']['sha']}")
        return False

    # shortcut: the held heads are kept in memory, so a restart tells the thread once more
    def owners(self, repository: str, pull: dict[str, Any], thread: str | None) -> bool:
        paths = [path for path in pull_files(self.token, repository, pull["number"]) if path.startswith(OWNER_PATHS)]
        if not paths:
            return False
        if pull["head"]["sha"] not in self.held:
            self.held.add(pull["head"]["sha"])
            note = OWNER_MERGE_NOTE.format(url=pull["html_url"], paths=", ".join(paths))
            logger.info(note)
            if thread is not None:
                self.inbox.threads.note(thread, note)
        return True

    # shortcut: the failed heads are kept in memory, so a restart works on a red pull request once more
    def work_again(self, repository: str, pull: dict[str, Any], runs: list[dict[str, Any]], thread: str | None) -> None:
        if pull["head"]["sha"] in self.failed or thread is None:
            return
        logs = failure_logs(self.token, repository, runs)
        self.failed.add(pull["head"]["sha"])
        self.inbox.threads.note(thread, RED_NOTE.format(url=pull["html_url"], runs=failures(runs)))
        self.inbox.resume(thread, WORK_AGAIN.format(url=pull["html_url"], runs=failures(runs), logs=logs))
        close_pull(self.token, repository, pull["number"])
        delete_branch(self.token, repository, pull["head"]["ref"])
        logger.info(f"{pull['html_url']} failed CI, so thread {thread} is queued again")

import re
import subprocess
from collections.abc import Callable
from concurrent.futures import Future
from datetime import UTC, datetime, timedelta

import httpx
from loguru import logger

from retrospeedlab.maintainer.followups import AGAIN, Outcome
from retrospeedlab.maintainer.github import (
    CI_FAILED,
    MAIN,
    PULL_MERGED,
    ci_state,
    close_pull,
    delete_branch,
    failure_logs,
    file_at,
    own_pulls,
    pull_state,
    workflow_runs,
)
from retrospeedlab.maintainer.inbox import Inbox
from retrospeedlab.maintainer.interface.components import note
from retrospeedlab.maintainer.interface.lifecycle import REASON_LENGTH, reason_of
from retrospeedlab.maintainer.limits import UsageLimit
from retrospeedlab.maintainer.merges import WORK_AGAIN, failures
from retrospeedlab.maintainer.repos import SUITE, Repo, mirror_git
from retrospeedlab.maintainer.sessions import RUN_FAILED, Sessions
from retrospeedlab.maintainer.settings import LabWindows
from retrospeedlab.maintainer.state import PlanWork, save_state

PLAN_PATH = "docs/{name}-implementation-plan.md"
PLAN_FILE = re.compile(r"docs/(?P<name>[\w-]+)-implementation-plan\.md")
HEADING = re.compile(r"^#{1,2} ")
STEPS = re.compile(r"^## (?:Steps|Open work)\b")
DESIGN = "## Design"
ITEM = re.compile(r"^(?:\d+\.|-) ")
OWNER_ITEM = re.compile(r"^(?:\d+\.|-) \(owner\)")
CHECK_EVERY = timedelta(minutes=5)
FAILURES_ALLOWED = 2
READ_FAILURES = (subprocess.CalledProcessError, BlockingIOError, httpx.HTTPError)
SWITCH_PATH = "/autonomy/switch"
SWITCH_TIMEOUT_SECONDS = 10.0
PAUSE = "pause plans"
RESUME = "resume plans"
WORK_ON = re.compile(r"^work on (?P<name>[\w-]+)$")
PAUSED = "⏸️ Plans pause until `resume plans`."
RESUMED = "▶️ Plans resume."
FIRST = "📋 The {name} plan goes first."
FINISHED = "✅ The {name} plan is finished."
CLOSED = "{url} was closed without a merge"
SPLIT = (
    "Split the plan's Design into a `## Steps` list of numbered items, each small enough for one session and with "
    "its next action, then implement the first of them."
)
REQUEST = """Work on the implementation plan {path} with the Kanso skill in .agents/skills/kanso, one step per
session. Implement exactly this step of it and nothing else:

{step}

Keep every check green. In the same commit, remove the step from the plan, or narrow it to what is left with a new
next action. When the step is too big for one session, split it in the plan into smaller steps and implement the
first. When no open item is left, delete the plan and move the decisions that still matter into the project docs.
Never work on an item tagged (owner): it is the owner's."""
STOPPED = """⏸️ The {name} plan paused: a step failed twice
{path}, the step:

{step}

The last failure: {reason}

Reply here to continue it, or say `work on {name}` to retry it."""


def listed(lines: list[str]) -> list[str]:
    found: list[str] = []
    inside = False
    for line in lines:
        if HEADING.match(line):
            inside = bool(STEPS.match(line))
        elif inside and ITEM.match(line):
            found.append(line)
        elif inside and found and line.startswith(" "):
            found[-1] += f"\n{line}"
    return found


def open_steps(text: str) -> list[str]:
    lines = text.splitlines()
    if not any(STEPS.match(line) for line in lines):
        return [SPLIT] if DESIGN in lines else []
    return [step for step in listed(lines) if not OWNER_ITEM.match(step)]


def chosen(texts: dict[str, str], work: PlanWork) -> tuple[str, str] | None:
    ready = {name: steps[0] for name, text in texts.items() if name not in work.stopped and (steps := open_steps(text))}
    for name in (work.first, work.plan, *ready):
        if name is not None and name in ready:
            return name, ready[name]
    return None


def born(repo: Repo, path: str) -> int:
    return int(mirror_git(repo, "log", "--diff-filter=A", "--format=%ct", MAIN, "--", path).split()[-1])


def read_plans(repo: Repo) -> dict[str, str]:
    entries = mirror_git(repo, "ls-tree", "--name-only", MAIN, "docs/").split()
    names = {path: found["name"] for path in entries if (found := PLAN_FILE.fullmatch(path)) is not None}
    oldest = sorted(names, key=lambda path: born(repo, path))
    return {names[path]: mirror_git(repo, "show", f"{MAIN}:{path}") for path in oldest}


def steered(work: PlanWork, said: str, exists: Callable[[str], bool]) -> str | None:
    if said in (PAUSE, RESUME):
        work.paused = said == PAUSE
        return PAUSED if work.paused else RESUMED
    found = WORK_ON.match(said)
    if found is None or not exists(PLAN_PATH.format(name=found["name"])):
        return None
    work.first = found["name"]
    work.stopped = [name for name in work.stopped if name != work.first]
    return FIRST.format(name=work.first)


class PlanRecord:
    def __init__(self, inbox: Inbox) -> None:
        self.inbox = inbox
        self.work = inbox.state.plans

    def forget(self, texts: dict[str, str]) -> None:
        if self.work.plan is not None and self.work.plan not in texts:
            self.inbox.channel.post(FINISHED.format(name=self.work.plan))
            self.work.plan, self.work.step, self.work.failures, self.work.note = None, None, 0, None
        if self.work.first not in texts:
            self.work.first = None
        self.work.stopped = [name for name in self.work.stopped if name in texts]
        self.save()

    def begin(self, name: str, step: str) -> str:
        if name != self.work.plan:
            self.work.failures, self.work.note = 0, None
        self.work.plan, self.work.step = name, step
        self.save()
        logger.info(f"Plan {name}: a session starts on {step.splitlines()[0]}")
        request = REQUEST.format(path=PLAN_PATH.format(name=name), step=step)
        return request if self.work.note is None else request + self.work.note

    def opened(self, url: str) -> None:
        self.work.pull = url
        self.save()

    def merged(self) -> None:
        self.work.pull, self.work.failures, self.work.note = None, 0, None
        self.save()

    def failed(self, reason: str, again: str) -> None:
        self.work.pull = None
        self.work.failures += 1
        self.work.note = again
        logger.warning(f"Plan {self.work.plan}: the step failed {self.work.failures} times: {reason}")
        if self.work.failures >= FAILURES_ALLOWED and self.work.plan is not None:
            name = self.work.plan
            shown = reason[:REASON_LENGTH]
            text = STOPPED.format(name=name, path=PLAN_PATH.format(name=name), step=self.work.step, reason=shown)
            self.inbox.threads.open(self.inbox.channel.send(note(text)), text, False)
            self.work.stopped.append(name)
            self.work.failures = 0
        self.save()

    def save(self) -> None:
        save_state(self.inbox.path, self.inbox.state)


def publishing_paused(api: str, key: str) -> bool:
    answer = httpx.get(f"{api}{SWITCH_PATH}", headers={"X-API-Key": key}, timeout=SWITCH_TIMEOUT_SECONDS)
    return answer.raise_for_status().json()["paused"]


class Plans:
    def __init__(
        self,
        sessions: Sessions,
        lab: LabWindows,
        token: str,
        read: Callable[[], dict[str, str]],
        start: Callable[[str], Outcome | None],
        held: Callable[[], bool],
    ) -> None:
        self.sessions = sessions
        self.record = PlanRecord(sessions.inbox)
        self.work = self.record.work
        self.lab = lab
        self.token = token
        self.read = read
        self.start = start
        self.held = held
        self.running: Future[Outcome | None] | None = None
        self.due = datetime.now(UTC)

    def busy(self) -> bool:
        return self.running is not None and not self.running.done()

    def command(self, text: str) -> str | None:
        return steered(self.work, text.strip().lower(), lambda path: file_at(self.token, SUITE, path, MAIN) is not None)

    def poll(self) -> None:
        if self.running is not None and self.running.done():
            running, self.running = self.running, None
            self.finish(running)
        now = datetime.now(UTC)
        if not self.idle(now):
            return
        self.due = now + CHECK_EVERY
        if self.waiting():
            return
        try:
            if self.held():
                return
            texts = self.read()
        except READ_FAILURES as error:
            logger.warning(f"The plans were not read: {error!r}")
            return
        self.record.forget(texts)
        if (found := chosen(texts, self.work)) is not None:
            self.running = self.sessions.executor.submit(self.start, self.record.begin(*found))

    def idle(self, now: datetime) -> bool:
        return (
            now >= self.due
            and self.running is None
            and self.sessions.running is None
            and not self.work.paused
            and not self.sessions.inbox.state.pending
            and now >= self.sessions.paused_until
            and not self.lab.blocks(now)
        )

    def waiting(self) -> bool:
        if (url := self.work.pull) is None:
            return False
        found = [pull for pull in own_pulls(self.token, SUITE) if pull["html_url"] == url]
        if not found and pull_state(self.token, SUITE, url.rsplit("/", 1)[1])[1] == PULL_MERGED:
            self.record.merged()
        elif not found:
            self.record.failed(CLOSED.format(url=url), AGAIN.format(reason=CLOSED.format(url=url)))
        elif ci_state(runs := workflow_runs(self.token, SUITE, found[0]["head"]["sha"])) != CI_FAILED:
            return True
        else:
            close_pull(self.token, SUITE, found[0]["number"])
            delete_branch(self.token, SUITE, found[0]["head"]["ref"])
            again = WORK_AGAIN.format(url=url, runs=failures(runs), logs=failure_logs(self.token, SUITE, runs))
            self.record.failed(f"CI failed on {url}: {failures(runs)}", again)
        return False

    def finish(self, running: Future[Outcome | None]) -> None:
        if isinstance(error := running.exception(), UsageLimit):
            self.sessions.paused_until = error.until
            logger.warning(f"{error}; plan sessions pause")
            return
        if error is not None:
            logger.opt(exception=error).error(f"A plan session raised: {error!r}")
            reason = RUN_FAILED.format(error=error)
        elif (outcome := running.result()) is None:
            return
        elif outcome.pull_requests:
            self.record.opened(outcome.pull_requests[0])
            return
        else:
            reason = outcome.dropped[0] if outcome.dropped else reason_of(outcome.summary)
        self.record.failed(reason, AGAIN.format(reason=reason))

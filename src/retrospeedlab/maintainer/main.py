import asyncio
import fcntl
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Annotated

import httpx
import sentry_sdk
import typer
from claude_agent_sdk import McpServerConfig
from kanso_runner.plans import read_plans
from loguru import logger

from retrospeedlab.github import open_pull_request
from retrospeedlab.maintainer import codex
from retrospeedlab.maintainer.agent import PROJECT_SETTINGS, SKILLS, answer_options, install_skills, options, work
from retrospeedlab.maintainer.articles.api import ArticleApi
from retrospeedlab.maintainer.articles.art import redo_art
from retrospeedlab.maintainer.articles.board import ARTICLES_DIR, ArticleBoard
from retrospeedlab.maintainer.articles.brand import brand_of
from retrospeedlab.maintainer.articles.launches import Launch, draft_launch, launch_next, public_readme
from retrospeedlab.maintainer.articles.weekly import Drafting, draft_article
from retrospeedlab.maintainer.bugsink import ALLOWED_TOOLS, SERVER_NAME, Bugsink, bugsink_server
from retrospeedlab.maintainer.discord import Channel
from retrospeedlab.maintainer.drift import Drift
from retrospeedlab.maintainer.enablings import Enablings
from retrospeedlab.maintainer.followups import Outcome
from retrospeedlab.maintainer.github import BRANCH_PREFIX, MAIN
from retrospeedlab.maintainer.inbox import Inbox, listen
from retrospeedlab.maintainer.interface.brief import brief
from retrospeedlab.maintainer.interface.buttons import Buttons
from retrospeedlab.maintainer.interface.clicks import DiscordClicks
from retrospeedlab.maintainer.interface.lifecycle import DENIED_NOTE
from retrospeedlab.maintainer.interface.workbench import Workbench
from retrospeedlab.maintainer.issues import IssueBoard, code_issue
from retrospeedlab.maintainer.limits import UsageLimit
from retrospeedlab.maintainer.merges import Merges
from retrospeedlab.maintainer.ops import SERVER_NAME as OPS_SERVER
from retrospeedlab.maintainer.ops import host_ops, ops_server, tool_names
from retrospeedlab.maintainer.plans import Plans, publishing_paused
from retrospeedlab.maintainer.prompt import render
from retrospeedlab.maintainer.proposals import ENABLE, Proposal, Proposals
from retrospeedlab.maintainer.repos import (
    AGENTS,
    ROOT,
    STOP_LEFTOVERS,
    SUITE,
    Repo,
    agent_git,
    agent_run,
    changed,
    collect,
    discard,
    failing_check,
    prepare,
    push,
    read_as_agent,
    suite_checks,
    sync,
    title,
)
from retrospeedlab.maintainer.reviews import APPROVED, Verdict, claude_review
from retrospeedlab.maintainer.runs import publish_run
from retrospeedlab.maintainer.sessions import Sessions
from retrospeedlab.maintainer.settings import (
    BUGSINK_TOKEN,
    DISCORD_CHANNEL,
    DISCORD_OWNER,
    DISCORD_PROMOTION_CHANNEL,
    DISCORD_TOKEN,
    GITHUB_TOKEN,
    UPLOAD_KEY,
    Settings,
    load_settings,
    secret,
    setup_logging,
)
from retrospeedlab.maintainer.summary import Summaries
from retrospeedlab.maintainer.threads import Threads

STAMP = "%Y-%m-%dT%H%M"
AGENT_DIR = "agent"
REPOS_DIR = "repos"
REPORTS_DIR = "reports"
MIRRORS_DIR = "mirrors"
LOGS_DIR = "logs"
LOCK_FILE = ".lock"
INBOX_LOG = "inbox.log"
CLAUDE_FOOTER = "\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)"
CODEX_FOOTER = "\n\n🤖 Generated with [Codex](https://developers.openai.com/codex)"
CODEX_SESSION = """

## This session

This session runs in Codex without the Bugsink and ops tools, so skip the steps that need them: the maintainer names
the Bugsink issue in the pull request, and it resolves once that is merged. When the cause is on a server rather than
in code, a full disk or a stopped service, change nothing and say so: the owner's reply in the thread hands it to a
session with the ops tools. Claude, not Codex, reviews your commit. The skills in {skills} are the team's methods;
read the one that fits, fix-a-bug for an error, before you start.

The newest event of the issue:

{trace}"""
NO_REPORT = "the session wrote no report"
PROPOSALS_DIR = "proposals"
ARTICLE_LOG = "article.log"
APPROVING = "approving-"
APPROVAL_FAILURES = (httpx.HTTPError, OSError, ValueError)

app = typer.Typer()


@dataclass(slots=True, frozen=True)
class Proposed:
    pull_requests: list[str]
    dropped: list[str]

    def add(self, url: str | None, line: str) -> None:
        if url is None:
            self.dropped.append(line)
            return
        logger.success(line)
        self.pull_requests.append(url)


@dataclass(slots=True, frozen=True)
class Author:
    footer: str
    review: Callable[[Repo, str, str], Verdict]


def suite_of(workspace: Path) -> Repo:
    name = SUITE.split("/")[-1]
    path = workspace / AGENT_DIR / REPOS_DIR / name
    return Repo(SUITE, path, workspace / MIRRORS_DIR / f"{name}.git", suite_checks(AGENTS))


# a pushed branch is never pushed again under a new name, so a pull request that did not open is reported, not retried
def proposed(repo: Repo, token: str, branch: str, commit: str, body: str) -> str | None:
    collect(repo, branch)
    push(repo, token, branch, commit)
    try:
        url = open_pull_request(token, repo.repository, branch, title(repo, branch), body)["html_url"]
    except httpx.HTTPError as error:
        logger.error(f"{repo.name}: {branch} is pushed but its pull request did not open: {error!r}")
        return None
    logger.success(f"{repo.name}: pull request {url}")
    return url


def dropped(repo: Repo, reason: str) -> str:
    logger.warning(f"{repo.name}: the change is dropped because {reason}")
    return f"No pull request for {repo.name}: {reason}, so its commit was dropped."


def reviewed(repo: Repo, token: str, branch: str, body: str, author: Author) -> tuple[str | None, str]:
    commit = agent_git(repo, "rev-parse", branch).strip()
    verdict = author.review(repo, commit, body)
    if not verdict.approved:
        return None, dropped(repo, f"{verdict.reviewer} rejected `{commit[:7]}`: {verdict.reason}")
    approval = f"{APPROVED.format(reviewer=verdict.reviewer, commit=commit)}: {verdict.reason}"
    url = proposed(repo, token, branch, commit, f"{body}\n\n{approval}{author.footer}")
    if url is None:
        return None, dropped(repo, f"the pull request for the pushed branch {branch} did not open; open it by hand")
    return url, f"{repo.name}: {approval}"


def propose(
    repo: Repo, token: str, branch: str, report: Path, fixes: str, environment: dict[str, str], author: Author
) -> Proposed:
    found = Proposed([], [])
    if changed(repo, branch):
        body = read_as_agent(report)
        if body is None:
            found.dropped.append(dropped(repo, NO_REPORT))
        elif (check := failing_check(repo, environment)) is not None:
            found.dropped.append(dropped(repo, f"`{check}` failed in the final checks"))
        else:
            found.add(*reviewed(repo, token, branch, body + fixes, author))
    discard(repo, branch)
    return found


def say_in(thread: str | None) -> Callable[[str], object]:
    if thread is None:
        return logger.info
    post = Channel(secret(DISCORD_TOKEN), secret(DISCORD_CHANNEL)).inside(thread).post
    return lambda text: post(brief(text))


def claude_session(
    settings: Settings, workspace: Path, request: str, cwd: Path, report: Path, bugsink: Bugsink, thread: str | None
) -> str | None:
    readable = (settings.signals.working, report.parent)
    ops = host_ops(say_in(thread))
    backend = DiscordClicks(settings.signals.api, secret(UPLOAD_KEY))
    servers: dict[str, McpServerConfig] = {
        SERVER_NAME: bugsink_server(bugsink),
        OPS_SERVER: ops_server(ops, Proposals(workspace / PROPOSALS_DIR), backend, thread),
    }
    agent_options = options(settings, cwd, readable, servers, [*ALLOWED_TOOLS, *tool_names(ops.table)])
    return asyncio.run(work(request, agent_options, settings.minutes))


def codex_session(settings: Settings, request: str, cwd: Path, bugsink: Bugsink, issue: str) -> str | None:
    trace = asyncio.run(bugsink.stacktrace(issue))
    bugsink.fixed.append(issue)
    told = request + CODEX_SESSION.format(skills=cwd / PROJECT_SETTINGS / SKILLS.name, trace=trace)
    return codex.code(told, cwd, settings.git.environment(), settings.minutes)


def session(
    settings: Settings, workspace: Path, stamp: str, message: str | None, thread: str | None, issue: str | None
) -> Outcome:
    fix = issue
    codex.require_agent_sign_in()
    token = secret(GITHUB_TOKEN)
    bugsink = Bugsink(settings.bugsink, secret(BUGSINK_TOKEN))
    branch = f"{BRANCH_PREFIX}{stamp}"
    repo = suite_of(workspace)
    sync(repo, token)
    prepare(repo, branch)
    report = workspace / AGENT_DIR / REPORTS_DIR / f"{stamp}.md"
    cwd = workspace / AGENT_DIR / REPOS_DIR
    install_skills(SKILLS, cwd)
    request = render(settings, repo, token, message, report)
    if fix is None:
        summary = claude_session(settings, workspace, request, cwd, report, bugsink, thread)
        author = Author(CLAUDE_FOOTER, codex.review)
    else:
        summary = codex_session(settings, request, cwd, bugsink, fix)
        author = Author(CODEX_FOOTER, partial(claude_review, settings))
    agent_run(ROOT, *STOP_LEFTOVERS)
    fixes = "".join(f"\n\nBugsink: {fixed}" for fixed in bugsink.fixed)
    found = propose(repo, token, branch, report, fixes, settings.git.environment(), author)
    publish_run(settings.signals.api, secret(UPLOAD_KEY), stamp, len(found.pull_requests), len(bugsink.fixed))
    return Outcome(tuple(found.pull_requests), tuple(found.dropped), summary)


def maintain(message: str | None, thread: str | None, issue: str | None) -> Outcome | None:
    settings = load_settings()
    workspace = settings.workspace
    for directory in (MIRRORS_DIR, LOGS_DIR):
        (workspace / directory).mkdir(parents=True, exist_ok=True)
    with (workspace / LOCK_FILE).open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            logger.info("Another maintainer run is active")
            return None
        stamp = datetime.now(UTC).strftime(STAMP)
        setup_logging(settings.log_level, workspace / LOGS_DIR / f"{stamp}.log")
        return session(settings, workspace, stamp, message, thread, issue)


@app.command()
def run() -> None:
    try:
        maintain(None, None, None)
    except UsageLimit as limit:
        logger.warning(f"{limit}; the scheduled run is skipped")


@app.command()
def ask(message: Annotated[str, typer.Option()]) -> None:
    maintain(message, None, None)


def article_mirror(settings: Settings) -> Path:
    codex.require_sign_in()
    repo = suite_of(settings.workspace)
    sync(repo, secret(GITHUB_TOKEN))
    return repo.mirror


def article_logging(settings: Settings) -> None:
    (settings.workspace / LOGS_DIR).mkdir(parents=True, exist_ok=True)
    setup_logging(settings.log_level, settings.workspace / LOGS_DIR / ARTICLE_LOG)


# a detached run that dies must still reach Bugsink before the process ends
def reported(what: str, work: Callable[[], None]) -> None:
    try:
        work()
    except Exception as error:
        logger.opt(exception=error).error(f"{what} failed: {error!r}")
        sentry_sdk.flush()
        raise


def drafting(settings: Settings) -> Drafting:
    mirror = article_mirror(settings)
    api = ArticleApi(settings.signals.api, secret(UPLOAD_KEY))
    channel = Channel(secret(DISCORD_TOKEN), secret(DISCORD_PROMOTION_CHANNEL))
    return Drafting(settings, api, channel, mirror, settings.workspace / AGENT_DIR / REPOS_DIR)


def write_article(settings: Settings) -> None:
    draft_article(drafting(settings))


def write_launch(settings: Settings, launch: Launch, readme: str) -> str:
    return draft_launch(drafting(settings), launch, readme)


def redraw_art(settings: Settings, slug: str, out: Path) -> None:
    brand = brand_of(article_mirror(settings))
    redo_art(settings.articles, brand, settings.workspace / AGENT_DIR / REPOS_DIR, slug, out)


@app.command()
def article() -> None:
    settings = load_settings()
    article_logging(settings)
    reported("The weekly article", partial(write_article, settings))


@app.command()
def launch() -> None:
    settings = load_settings()
    article_logging(settings)
    today = datetime.now(UTC).date()
    write = partial(write_launch, settings)
    reported("The launch article", partial(launch_next, settings.workspace / ARTICLES_DIR, today, public_readme, write))


@app.command()
def article_art(slug: Annotated[str, typer.Argument()], out: Annotated[Path, typer.Option()]) -> None:
    settings = load_settings()
    article_logging(settings)
    reported(f"The art of {slug}", partial(redraw_art, settings, slug, out))


def approve(proposals: Proposals, enablings: Enablings, backend: DiscordClicks, proposal: str) -> None:
    found = proposals.read(proposal)
    running = f"{APPROVING}{proposal}"
    if found is None or any(thread.name == running for thread in threading.enumerate()):
        logger.info(f"Proposal {proposal} runs, ran or went already")
    elif found.words[0] == ENABLE:
        enablings.watch(found)
        proposals.take(proposal)
    else:
        threading.Thread(target=run_approved, args=(proposals, backend, found), name=running, daemon=True).start()


# the ssh call may take minutes, so it runs beside the button loop; a step that ran is deleted, whatever its exit code
def run_approved(proposals: Proposals, backend: DiscordClicks, proposal: Proposal) -> None:
    try:
        host_ops(say_in(proposal.thread)).send(proposal.host, proposal.words, (backend.approval(proposal.id),))
    except APPROVAL_FAILURES as error:
        logger.opt(exception=error).error(f"Approved proposal {proposal.id} did not run, so it stays: {error!r}")
        return
    proposals.take(proposal.id)


def deny(proposals: Proposals, threads: Threads, proposal: str) -> None:
    taken = proposals.take(proposal)
    if taken is None:
        logger.info(f"Proposal {proposal} ran or went already")
        return
    threads.note(taken.thread, DENIED_NOTE.format(step=" ".join(taken.words), host=taken.host))


# the inbox reads the mirror only while no session holds it
def plan_texts(settings: Settings, token: str) -> dict[str, str]:
    repo = suite_of(settings.workspace)
    with (settings.workspace / LOCK_FILE).open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        sync(repo, token)
        return read_plans(repo.mirror, MAIN)


@app.command()
def inbox() -> None:
    settings = load_settings()
    (settings.workspace / LOGS_DIR).mkdir(parents=True, exist_ok=True)
    setup_logging(settings.log_level, settings.workspace / LOGS_DIR / INBOX_LOG)
    channel = Channel(secret(DISCORD_TOKEN), secret(DISCORD_CHANNEL))
    owner = secret(DISCORD_OWNER)
    plans: Plans
    issues: IssueBoard
    owner_inbox = Inbox(channel, owner, settings.workspace, lambda text: plans.command(text))
    sessions = Sessions(
        owner_inbox,
        lambda request: maintain(request.text, request.thread, code_issue(issues.shown, request)),
        lambda: plans.busy(),
        lambda thread: issues.resolve(thread),
    )
    summaries = Summaries(answer_options(settings.summary_model, settings.workspace / AGENT_DIR / REPOS_DIR), sessions)
    bugsink = Bugsink(settings.bugsink, secret(BUGSINK_TOKEN))
    issues = IssueBoard(bugsink, owner_inbox, summaries, settings.workspace)
    clicks = DiscordClicks(settings.signals.api, secret(UPLOAD_KEY))
    proposals = Proposals(settings.workspace / PROPOSALS_DIR)
    token = secret(GITHUB_TOKEN)
    plans = Plans(
        sessions,
        settings.lab,
        token,
        partial(plan_texts, settings, token),
        partial(maintain, thread=None, issue=None),
        partial(publishing_paused, settings.signals.api, secret(UPLOAD_KEY)),
    )
    enablings = Enablings(settings.workspace, host_ops(logger.debug), owner_inbox.threads.note)
    approved = partial(approve, proposals, enablings, clicks)
    workbench = Workbench(owner_inbox, sessions, issues, token, proposals)
    buttons = Buttons(workbench, clicks, approved, partial(deny, proposals, owner_inbox.threads))
    buttons.start()
    merges = Merges(owner_inbox, workbench.histories, SUITE, settings.lab, token, proposals)
    articles = ArticleBoard(
        Channel(secret(DISCORD_TOKEN), secret(DISCORD_PROMOTION_CHANNEL)),
        ArticleApi(settings.signals.api, secret(UPLOAD_KEY)),
        settings.workspace / ARTICLES_DIR,
        settings.articles.renew_days,
    )
    drift = Drift(token, host_ops(logger.debug), proposals, enablings, owner_inbox)
    steps = (
        issues.poll,
        owner_inbox.poll,
        sessions.step,
        plans.poll,
        workbench.poll,
        merges.poll,
        enablings.poll,
        drift.poll,
        articles.poll,
    )
    listen(steps, buttons.react, settings.poll_seconds)

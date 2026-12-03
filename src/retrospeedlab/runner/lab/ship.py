import os
import shlex
import subprocess
import tempfile
from pathlib import Path

import httpx
from loguru import logger

from retrospeedlab.addresses import SUITE_REPOSITORY, SUITE_URL
from retrospeedlab.engine.atomic import READABLE, atomic_write
from retrospeedlab.github import AutoMergeRefused, enable_auto_merge, git_auth, open_pull_request
from retrospeedlab.runner.lab.session import stop_agent
from retrospeedlab.runner.lab.workspace import COLLECTION_IN_CLONE, GITHUB_TOKEN, git
from retrospeedlab.runner.settings import LabSettings
from retrospeedlab.search.lab.agent import as_agent
from retrospeedlab.search.lab.tracing import DEPLOYED, REJECTED

NOTES = "notes"
MAIN = "main"
LAB_BRANCH = "refs/heads/lab"
SECONDS_PER_MINUTE = 60
SHIPPABLE = (COLLECTION_IN_CLONE, Path("tests") / "games")
NO_REPORT = "The lab run wrote no report."
FOOTER = "\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)"
OPENED = "Opened pull request {url}, merges when CI passes."


def passes(command: list[str], clone: Path, environment: dict[str, str], minutes: int) -> bool:
    logger.info(f"Lab check: {shlex.join(command)}")
    try:
        result = subprocess.run(
            as_agent(command), cwd=clone, env=environment, timeout=minutes * SECONDS_PER_MINUTE, check=False
        )
    except subprocess.TimeoutExpired:
        logger.warning(f"Lab check timed out after {minutes} minutes: {shlex.join(command)}")
        stop_agent()
        return False
    if result.returncode != 0:
        logger.warning(f"Lab check failed with exit code {result.returncode}: {shlex.join(command)}")
    return result.returncode == 0


def outside_games(clone: Path, environment: dict[str, str], base: str) -> list[str]:
    changed = git(clone, environment, "diff", "--name-only", f"{base}..HEAD").splitlines()
    return [name for name in changed if not any(Path(name).is_relative_to(folder) for folder in SHIPPABLE)]


def rebased(clone: Path, environment: dict[str, str]) -> bool:
    git(clone, environment, "reset", "--hard", "--quiet", "HEAD")
    git(clone, environment, "clean", "-d", "--force", "--quiet")
    git(clone, environment, "fetch", "--quiet", "origin", MAIN)
    try:
        git(clone, environment, "rebase", "--quiet", f"origin/{MAIN}")
    except subprocess.CalledProcessError as error:
        logger.warning(f"The lab's commits do not rebase onto {MAIN}: {error.stderr.strip()}")
        git(clone, environment, "rebase", "--abort")
        return False
    return True


def bundle(clone: Path) -> bytes:
    command = as_agent(["git", "-C", str(clone), "bundle", "create", "-", "HEAD"])
    return subprocess.run(command, capture_output=True, check=True).stdout


def github_token() -> str:
    if GITHUB_TOKEN not in os.environ:
        raise RuntimeError(f"The lab opens pull requests on the suite repository and needs {GITHUB_TOKEN}")
    return os.environ[GITHUB_TOKEN]


def pushed(clone: Path, checked: str, branch: str, token: str) -> str | None:
    with tempfile.TemporaryDirectory() as folder:
        commits = Path(folder) / "lab.bundle"
        commits.write_bytes(bundle(clone))
        own = ["git", "-C", folder]
        subprocess.run([*own, "init", "--quiet", "--bare"], capture_output=True, check=True)
        subprocess.run([*own, "fetch", "--quiet", str(commits), f"HEAD:{LAB_BRANCH}"], capture_output=True, check=True)
        bundled = subprocess.run([*own, "rev-parse", LAB_BRANCH], capture_output=True, text=True, check=True).stdout
        if bundled.strip() != checked:
            logger.warning(f"The lab clone moved from its checked commit {checked} to {bundled.strip()}")
            return None
        subject = subprocess.run(
            [*own, "log", "-1", "--format=%s", LAB_BRANCH], capture_output=True, text=True, check=True
        )
        push = [*own, "push", "--quiet", SUITE_URL, f"{LAB_BRANCH}:refs/heads/{branch}"]
        result = subprocess.run(
            push, env={**os.environ, **git_auth(token)}, capture_output=True, text=True, check=False
        )
    if result.returncode != 0:
        logger.warning(f"The lab's commits were not pushed: {result.stderr.strip()}")
        return None
    return subject.stdout.strip()


# the agent wrote the report, so it is read as the agent: a link it planted cannot reveal the runner's files
def report_text(report: Path) -> str | None:
    result = subprocess.run(as_agent(["cat", "--", str(report)]), capture_output=True, text=True, check=False)
    return result.stdout if result.returncode == 0 else None


def proposed(clone: Path, checked: str, branch: str, report: Path) -> str | None:
    stop_agent()
    token = github_token()
    subject = pushed(clone, checked, branch, token)
    if subject is None:
        return None
    text = report_text(report)
    body = (NO_REPORT if text is None else text) + FOOTER
    try:
        pull = open_pull_request(token, SUITE_REPOSITORY, branch, subject, body)
        enable_auto_merge(token, pull)
    except (httpx.HTTPError, AutoMergeRefused) as error:
        logger.error(f"The lab's branch {branch} is pushed but its pull request does not merge by itself: {error!r}")
        return None
    if text is not None:
        atomic_write(report, f"{text.rstrip()}\n\n{OPENED.format(url=pull['html_url'])}\n".encode(), READABLE)
    return pull["html_url"]


def ship(
    lab: LabSettings, clone: Path, base: str, environment: dict[str, str], verify: list[str], branch: str, report: Path
) -> tuple[str, int]:
    commits = int(git(clone, environment, "rev-list", "--count", f"{base}..HEAD"))
    if commits == 0:
        logger.info("The lab run made no commit")
        return NOTES, commits
    if outside := outside_games(clone, environment, base):
        logger.warning(f"The lab changed files outside the games and their tests: {', '.join(outside)}")
        return REJECTED, commits
    checks = [*map(shlex.split, lab.checks), verify]
    if not rebased(clone, environment):
        return REJECTED, commits
    if not all(passes(check, clone, environment, lab.check_minutes) for check in checks):
        return REJECTED, commits
    if (url := proposed(clone, git(clone, environment, "rev-parse", "HEAD"), branch, report)) is None:
        return REJECTED, commits
    logger.info(f"The lab's {commits} commits: {OPENED.format(url=url)}")
    return DEPLOYED, commits

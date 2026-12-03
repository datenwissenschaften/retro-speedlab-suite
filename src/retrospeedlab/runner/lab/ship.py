import shlex
import subprocess
import tempfile
from pathlib import Path

from loguru import logger

from retrospeedlab.runner.lab.session import stop_agent
from retrospeedlab.runner.lab.workspace import COLLECTION_IN_CLONE, PUSH_URL, deploy_key, git
from retrospeedlab.runner.settings import LabSettings
from retrospeedlab.search.lab.agent import as_agent
from retrospeedlab.search.lab.tracing import DEPLOYED, REJECTED

NOTES = "notes"
MAIN = "main"
LAB_BRANCH = "refs/heads/lab"
SECONDS_PER_MINUTE = 60
SHIPPABLE = (COLLECTION_IN_CLONE, Path("tests") / "games")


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


def pushed(clone: Path, checked: str) -> bool:
    stop_agent()
    with tempfile.TemporaryDirectory() as folder, deploy_key() as keyed:
        commits = Path(folder) / "lab.bundle"
        commits.write_bytes(bundle(clone))
        own = ["git", "-C", folder]
        subprocess.run([*own, "init", "--quiet", "--bare"], capture_output=True, check=True)
        subprocess.run([*own, "fetch", "--quiet", str(commits), f"HEAD:{LAB_BRANCH}"], capture_output=True, check=True)
        bundled = subprocess.run([*own, "rev-parse", LAB_BRANCH], capture_output=True, text=True, check=True).stdout
        if bundled.strip() != checked:
            logger.warning(f"The lab clone moved from its checked commit {checked} to {bundled.strip()}")
            return False
        push = [*own, "push", "--quiet", PUSH_URL, f"{LAB_BRANCH}:refs/heads/{MAIN}"]
        result = subprocess.run(push, env=keyed, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        logger.warning(f"The lab's commits were not pushed: {result.stderr.strip()}")
    return result.returncode == 0


def ship(lab: LabSettings, clone: Path, base: str, environment: dict[str, str], verify: list[str]) -> tuple[str, int]:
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
    if not pushed(clone, git(clone, environment, "rev-parse", "HEAD")):
        return REJECTED, commits
    logger.info(f"The lab's {commits} commits are on {MAIN}")
    return DEPLOYED, commits

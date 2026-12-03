import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from loguru import logger

from retrospeedlab.maintainer.limits import CLAUDE, CODEX, codex_limit
from retrospeedlab.maintainer.repos import TIMED_OUT, Repo
from retrospeedlab.maintainer.reviews import APPROVE, Verdict, prompt
from retrospeedlab.maintainer.settings import CODEX_HOME, redacted, secret

SCHEMA = Path(__file__).with_name("review.schema.json")
REVIEW_LIMIT = ("timeout", "--kill-after=60", "30m")
READ_ONLY = ("exec", "--ephemeral", "--ignore-user-config", "--sandbox", "read-only", "--color", "never")
SIGNED_IN = ("codex", "login", "status")
CODEX_AS_AGENT = "codex-as-agent"
CODE = (
    CODEX_AS_AGENT,
    "exec",
    "--ephemeral",
    "--ignore-user-config",
    "--sandbox",
    "danger-full-access",
    "--skip-git-repo-check",
    "--color",
    "never",
)
AGENT_SIGNED_IN = (CODEX_AS_AGENT, "login", "status")
FAILURE_TAIL = 300
LIMIT_TAIL = 2000
SIGN_IN = (
    "Codex is not signed in, so the article gets no cover. Sign in once with the owner's ChatGPT account: "
    'ssh -t "$RUNNER_DOKKU" run retro-speedlab-maintainer codex login --device-auth'
)
AGENT_SIGN_IN = (
    "Codex is not signed in for the coding sessions and reviews. Sign in once with the owner's ChatGPT account: "
    'ssh -t "$RUNNER_DOKKU" run retro-speedlab-maintainer codex-as-agent login --device-auth'
)


def environment() -> dict[str, str]:
    return {name: secret(name) for name in ("PATH", "HOME", CODEX_HOME)}


def require_sign_in() -> None:
    if subprocess.run(SIGNED_IN, capture_output=True, env=environment()).returncode != 0:
        raise RuntimeError(SIGN_IN)


def require_agent_sign_in() -> None:
    if subprocess.run(AGENT_SIGNED_IN, capture_output=True).returncode != 0:
        raise RuntimeError(AGENT_SIGN_IN)


def review(repo: Repo, commit: str, report: str) -> Verdict:
    command = [*REVIEW_LIMIT, CODEX_AS_AGENT, *READ_ONLY, "--cd", str(repo.path), "--output-schema", str(SCHEMA), "-"]
    request = prompt(repo, commit, report, CLAUDE).encode()
    result = subprocess.run(command, input=request, capture_output=True, env={"PATH": secret("PATH")})
    output = (result.stdout + result.stderr).decode(errors="replace")
    if result.returncode != 0 and (limit := codex_limit(output[-LIMIT_TAIL:], datetime.now(UTC))) is not None:
        raise limit
    if result.returncode == TIMED_OUT:
        return Verdict(CODEX, False, f"the Codex review ran out of its {REVIEW_LIMIT[-1]}")
    if result.returncode != 0:
        return Verdict(CODEX, False, f"the Codex review failed: {redacted(output)[-FAILURE_TAIL:].strip()}")
    try:
        answer = json.loads(result.stdout)
    except ValueError:
        return Verdict(CODEX, False, "Codex answered without a verdict")
    logger.info(f"{repo.name}: Codex {answer['verdict']} {commit}: {answer['reason']}")
    return Verdict(CODEX, answer["verdict"] == APPROVE, redacted(answer["reason"]))


def code(request: str, cwd: Path, git: dict[str, str], minutes: int) -> str | None:
    limit = ("timeout", "--kill-after=60", f"{minutes}m")
    result = subprocess.run(
        [*limit, *CODE, "--cd", str(cwd), "-"], input=request.encode(), capture_output=True, env={**os.environ, **git}
    )
    said, progress = result.stdout.decode(errors="replace"), result.stderr.decode(errors="replace")
    logger.info(redacted(progress))
    if result.returncode == TIMED_OUT:
        logger.warning(f"The Codex session ran out of its {minutes} minutes")
        return None
    if result.returncode != 0 and (found := codex_limit(progress[-LIMIT_TAIL:], datetime.now(UTC))) is not None:
        raise found
    if result.returncode != 0:
        raise RuntimeError(f"The Codex session failed: {redacted(progress)[-FAILURE_TAIL:].strip()}")
    return said.strip() or None

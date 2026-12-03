import subprocess

from repo_steward.environment import secret

CODEX_HOME = "CODEX_HOME"
SIGNED_IN = ("codex", "login", "status")
SIGN_IN = (
    "Codex is not signed in, so the article gets no cover. Sign in once with the owner's ChatGPT account: "
    'ssh -t "$RUNNER_DOKKU" run retro-speedlab-maintainer codex login --device-auth'
)


# the articles' Codex signs in apart from the agent's, under CODEX_HOME
def environment() -> dict[str, str]:
    return {name: secret(name) for name in ("PATH", "HOME", CODEX_HOME)}


def require_sign_in() -> None:
    if subprocess.run(SIGNED_IN, capture_output=True, env=environment()).returncode != 0:
        raise RuntimeError(SIGN_IN)

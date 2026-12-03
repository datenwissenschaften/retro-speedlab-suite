import base64
import os
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from retrospeedlab.addresses import SUITE_REPOSITORY, SUITE_URL
from retrospeedlab.engine.atomic import OWNER_ONLY
from retrospeedlab.runner.settings import LabSettings
from retrospeedlab.search.lab.agent import as_agent
from retrospeedlab.search.ui.relay import UPLOAD_KEY

DEPLOY_KEY = "LAB_DEPLOY_KEY"
WORKSPACE = ".lab"
AGENT_FOLDER = "agent"
SHARED = 0o1777
AGENT_WRITABLE = 0o775
CLONE = "retro-speedlab-suite"
PUSH_URL = f"git@github.com:{SUITE_REPOSITORY}.git"
COLLECTION_IN_CLONE = Path("src") / "retrospeedlab" / "games"
GITHUB_HOST_KEY = "github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl\n"
HIDDEN_VARIABLES = frozenset({DEPLOY_KEY, UPLOAD_KEY, "BUGSINK_DSN", "VIRTUAL_ENV"})


def workspace(working: Path) -> Path:
    return working / WORKSPACE


def agent_folder(working: Path) -> Path:
    return workspace(working) / AGENT_FOLDER


def git(clone: Path, environment: dict[str, str], *arguments: str) -> str:
    command = as_agent(["git", "-C", str(clone), *arguments])
    return subprocess.run(command, env=environment, capture_output=True, text=True, check=True).stdout.strip()


@contextmanager
def deploy_key() -> Iterator[dict[str, str]]:
    if DEPLOY_KEY not in os.environ:
        raise RuntimeError(f"The lab pushes to the suite repository and needs {DEPLOY_KEY}")
    with tempfile.TemporaryDirectory() as folder:
        key, known_hosts = Path(folder) / "key", Path(folder) / "known_hosts"
        key.touch(mode=OWNER_ONLY)
        key.write_bytes(base64.b64decode(os.environ[DEPLOY_KEY]))
        known_hosts.write_text(GITHUB_HOST_KEY, encoding="utf-8")
        options = f"-o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile={known_hosts}"
        yield {**os.environ, "GIT_SSH_COMMAND": f"ssh -i {key} {options}"}


def tools_environment(working: Path) -> dict[str, str]:
    environment = {name: value for name, value in os.environ.items() if name not in HIDDEN_VARIABLES}
    folder = agent_folder(working)
    return {**environment, "UV_PROJECT_ENVIRONMENT": str(folder / "venv"), "XDG_CACHE_HOME": str(folder / "cache")}


def checkout(lab: LabSettings, working: Path) -> Path:
    folder = agent_folder(working)
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(SHARED)
    clone = folder / CLONE
    environment = tools_environment(working)
    subprocess.run(as_agent(["rm", "-rf", str(clone)]), env=environment, check=True)
    subprocess.run(as_agent(["git", "clone", "--quiet", SUITE_URL, str(clone)]), env=environment, check=True)
    git(clone, environment, "config", "user.name", lab.git_name)
    git(clone, environment, "config", "user.email", lab.git_email)
    return clone

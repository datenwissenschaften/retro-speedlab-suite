import os
import subprocess
from pathlib import Path

from retrospeedlab.addresses import SUITE_URL
from retrospeedlab.runner.settings import LabSettings
from retrospeedlab.search.lab.agent import as_agent
from retrospeedlab.search.ui.relay import UPLOAD_KEY

GITHUB_TOKEN = "GITHUB_TOKEN"
WORKSPACE = ".lab"
AGENT_FOLDER = "agent"
SHARED = 0o1777
AGENT_WRITABLE = 0o775
CLONE = "retro-speedlab-suite"
COLLECTION_IN_CLONE = Path("src") / "retrospeedlab" / "games"
HIDDEN_VARIABLES = frozenset({GITHUB_TOKEN, UPLOAD_KEY, "BUGSINK_DSN", "VIRTUAL_ENV"})


def workspace(working: Path) -> Path:
    return working / WORKSPACE


def agent_folder(working: Path) -> Path:
    return workspace(working) / AGENT_FOLDER


def git(clone: Path, environment: dict[str, str], *arguments: str) -> str:
    command = as_agent(["git", "-C", str(clone), *arguments])
    return subprocess.run(command, env=environment, capture_output=True, text=True, check=True).stdout.strip()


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

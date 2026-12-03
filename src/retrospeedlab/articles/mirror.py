import os
import subprocess
from pathlib import Path

from retrospeedlab.addresses import SUITE_REPOSITORY
from retrospeedlab.github import MAIN, clone_url, git_auth


# the articles keep their own mirror, so they never wait for the steward's session lock
def synced(mirror: Path, token: str) -> Path:
    environment = {**os.environ, **git_auth(token)}
    if not mirror.is_dir():
        clone = ["git", "clone", "--quiet", "--bare", clone_url(SUITE_REPOSITORY), str(mirror)]
        subprocess.run(clone, check=True, env=environment)
    fetch = ["git", "-C", str(mirror), "fetch", "--quiet", "origin", f"+refs/heads/{MAIN}:refs/heads/{MAIN}"]
    subprocess.run(fetch, check=True, env=environment)
    return mirror

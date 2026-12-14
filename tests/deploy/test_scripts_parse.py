import subprocess
from pathlib import Path

import pytest

DEPLOY = Path(__file__).parents[2] / "deploy"
SCRIPTS = sorted(DEPLOY.rglob("*.sh"))
# These install files on Kura, whose Rust coreutils install cannot read /dev/stdin.
ON_KURA = [DEPLOY / "ops" / "setup.sh", DEPLOY / "disk" / "setup.sh"]


@pytest.mark.parametrize("script", SCRIPTS, ids=[script.relative_to(DEPLOY).as_posix() for script in SCRIPTS])
def test_every_deploy_script_parses(script: Path) -> None:
    parsed = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, check=False)
    assert parsed.returncode == 0, parsed.stderr


@pytest.mark.parametrize("script", ON_KURA, ids=[script.relative_to(DEPLOY).as_posix() for script in ON_KURA])
def test_a_script_for_kura_writes_files_without_install_from_stdin(script: Path) -> None:
    assert "/dev/stdin" not in script.read_text(encoding="utf-8")

import subprocess
from pathlib import Path

SETUP = Path(__file__).parents[2] / "deploy" / "proxy" / "setup.sh"
FAKE_SSH = '#!/bin/sh\necho "ssh $*" >>"${CALLS}"\n'
LISTENER = "dokku-event-listener"


def set_up(tmp_path: Path) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "ssh").write_text(FAKE_SSH, encoding="utf-8")
    (tmp_path / "bin" / "ssh").chmod(0o755)
    calls = tmp_path / "calls"
    done = subprocess.run(
        ["bash", str(SETUP)],
        capture_output=True,
        text=True,
        check=False,
        env={
            "PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin",
            "CALLS": str(calls),
            "MAIN_SERVER": "mado",
            "DATA_SERVER": "kura",
        },
    )
    return done, calls.read_text(encoding="utf-8").splitlines()


def test_mado_and_kura_run_the_listener_that_rebuilds_a_restarted_container_proxy(tmp_path: Path) -> None:
    done, calls = set_up(tmp_path)
    assert done.returncode == 0, done.stderr
    for server in ("mado", "kura"):
        installs = [call for call in calls if call.startswith(f"ssh {server} ") and "apt-get install" in call]
        assert any(call.endswith(LISTENER) for call in installs)
        assert f"ssh {server} sudo --non-interactive systemctl enable --now {LISTENER}" in calls
        assert f"ssh {server} systemctl is-active --quiet {LISTENER}" in calls

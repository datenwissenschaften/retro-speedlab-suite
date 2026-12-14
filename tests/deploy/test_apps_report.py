import json
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[2] / "deploy" / "hosts" / "apps-report.sh"
KEY_FILE = "/etc/apps-report/upload-key"
FAKE_DOKKU = """#!/bin/sh
case "$*" in
    "--quiet apps:list") [ -n "${DOKKU_FAILS}" ] && exit 1; printf 'backend\\nshop\\n' ;;
    "domains:report backend --domains-app-vhosts") echo "api.example.com sso.example.com" ;;
    "domains:report shop --domains-app-vhosts") echo "" ;;
    *) exit 1 ;;
esac
"""
FAKE_DOCKER = """#!/bin/sh
case "$1" in
    ps) printf 'backend.web.1\\trunning\\nbackend.worker.1\\trunning\\nshop.web.1\\texited\\n'
        printf 'backend.web.1.upcoming-123\\tcreated\\n' ;;
    stats) printf 'backend.web.1\\t1.50%%\\t100MiB / 1GiB\\nbackend.worker.1\\t0.25%%\\t512KiB / 1GiB\\n'
        printf 'backend.web.1.upcoming-123\\t--\\t-- / --\\nother-db\\t3.00%%\\t1GiB / 2GiB\\n' ;;
    *) exit 1 ;;
esac
"""
FAKE_CURL = """#!/usr/bin/env bash
for arg in "$@"; do [[ "${arg}" == @/dev/fd/* ]] && cat "${arg#@}" >>"${CALLS}/headers"; done
printf '%s\\n' "$@" >"${CALLS}/args"
cat >"${CALLS}/body"
"""


@pytest.fixture
def server(tmp_path: Path) -> Path:
    key = tmp_path / "upload-key"
    key.write_text("upload-key\n", encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8").replace(KEY_FILE, str(key))
    (tmp_path / "apps-report.sh").write_text(script, encoding="utf-8")
    (tmp_path / "bin").mkdir()
    (tmp_path / "calls").mkdir()
    for name, fake in (("dokku", FAKE_DOKKU), ("docker", FAKE_DOCKER), ("curl", FAKE_CURL)):
        (tmp_path / "bin" / name).write_text(fake, encoding="utf-8")
        (tmp_path / "bin" / name).chmod(0o755)
    return tmp_path


def report(server: Path, failing: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(server / "apps-report.sh"), "mado"],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": f"{server / 'bin'}:{os.environ['PATH']}", "CALLS": str(server / "calls"), "DOKKU_FAILS": failing},
    )


def test_the_report_puts_every_dokku_app_with_its_processes_usage_and_domains(server: Path) -> None:
    done = report(server, "")
    assert done.returncode == 0, done.stderr
    calls = server / "calls"
    assert (calls / "headers").read_text(encoding="utf-8") == "X-API-Key: upload-key\n"
    url = (calls / "args").read_text(encoding="utf-8").splitlines()[-1]
    assert url == "https://api.retrospeedlab.com/hosts/mado/apps"
    assert json.loads((calls / "body").read_text(encoding="utf-8")) == {
        "apps": [
            {
                "name": "backend",
                "running": True,
                "processes": 2,
                "cpu_percent": 1.75,
                "memory_bytes": 100 * 1048576 + 512 * 1024,
                "domains": ["api.example.com", "sso.example.com"],
            },
            {"name": "shop", "running": False, "processes": 1, "cpu_percent": 0, "memory_bytes": 0, "domains": []},
        ]
    }


def test_a_failing_dokku_sends_no_report(server: Path) -> None:
    done = report(server, "yes")
    assert done.returncode != 0
    assert not (server / "calls" / "body").exists()

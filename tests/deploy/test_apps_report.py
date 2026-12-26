import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import cast

import pytest
from pytest_bdd import given, parsers, scenario, then, when

SCRIPT = Path(__file__).parents[2] / "deploy" / "hosts" / "apps-report.sh"
KEY_FILE = "/etc/apps-report/upload-key"
SERVICES = "/var/lib/dokku/services"
USER_CRONTABS = "/var/spool/cron/crontabs"
SYSTEM_CRONTABS = "/etc/cron.d"
BACKUP_RUN = 1797200000
FAKE_DOKKU = """#!/bin/sh
case "$*" in
    "--quiet apps:list") [ -n "${DOKKU_FAILS}" ] && exit 1; printf 'backend\\nshop\\n' ;;
    "domains:report backend --domains-app-vhosts") echo "api.example.com sso.example.com" ;;
    "domains:report shop --domains-app-vhosts") echo "" ;;
    *) exit 1 ;;
esac
"""
FAKE_DOCKER = """#!/bin/sh
case "$*" in
    "ps --all --filter label=com.dokku.app-name"*)
        printf 'backend.web.1\\trunning\\nbackend.worker.1\\trunning\\nshop.web.1\\texited\\n'
        printf 'backend.web.1.upcoming-123\\tcreated\\n' ;;
    "ps --all --filter label=dokku=service"*) printf 'dokku.postgres.backend-db\\trunning\\n' ;;
    stats*) printf 'backend.web.1\\t1.50%%\\t100MiB / 1GiB\\nbackend.worker.1\\t0.25%%\\t512KiB / 1GiB\\n'
        printf 'backend.web.1.upcoming-123\\t--\\t-- / --\\nother-db\\t3.00%%\\t1GiB / 2GiB\\n' ;;
    *) exit 1 ;;
esac
"""
FAKE_SYSTEMCTL = """#!/bin/sh
case "$*" in
    "show --property=Id,LoadState,ActiveState,UnitFileState "*)
        printf 'Id=nginx.service\\nLoadState=loaded\\nActiveState=active\\nUnitFileState=enabled\\n\\n'
        printf 'Id=fail2ban.service\\nLoadState=loaded\\nActiveState=failed\\nUnitFileState=enabled\\n\\n'
        printf 'Id=redis-server.service\\nLoadState=loaded\\nActiveState=inactive\\nUnitFileState=disabled\\n\\n'
        printf 'Id=nsd.service\\nLoadState=not-found\\nActiveState=inactive\\nUnitFileState=\\n' ;;
    "list-timers --all --output=json")
        echo '[{"unit": "certs.timer", "activates": "certs.service", "last": 1797200000123456},'
        echo ' {"unit": "fresh.timer", "activates": "fresh.service", "last": 0},'
        echo ' {"unit": "orphan.timer", "activates": null, "last": null}]' ;;
    "show --property=Id,Result certs.service fresh.service")
        printf 'Id=certs.service\\nResult=%s\\n\\nId=fresh.service\\nResult=success\\n' "${CERTS_RESULT}" ;;
    *) exit 1 ;;
esac
"""
FAKE_DPKG_QUERY = """#!/bin/sh
case "$2" in
    */e2scrub_all) echo "e2fsprogs: $2" ;;
    *) exit 1 ;;
esac
"""
FAKE_CURL = """#!/usr/bin/env bash
for arg in "$@"; do [[ "${arg}" == @/dev/fd/* ]] && cat "${arg#@}" >>"${CALLS}/headers"; done
url="${*: -1}"
echo "${url}" >>"${CALLS}/urls"
cat >"${CALLS}/${url##*/}"
"""
# The servers, CI and the maintainer image have jq; elsewhere only the report tests that reach it skip.
NEEDS_JQ = pytest.mark.skipif(shutil.which("jq") is None, reason="apps-report.sh needs jq")


@pytest.fixture
def server(tmp_path: Path) -> Path:
    key = tmp_path / "upload-key"
    key.write_text("upload-key\n", encoding="utf-8")
    database = tmp_path / "services" / "postgres" / "backend-db"
    (database / "data").mkdir(parents=True)
    (database / "data" / "table").write_bytes(b"x" * 1000)
    (database / "LINKS").write_text("backend\nshop\n", encoding="utf-8")
    shop = tmp_path / "services" / "mysql" / "shop-db"
    (shop / "data").mkdir(parents=True)
    (shop / "LINKS").write_text("", encoding="utf-8")
    logs = tmp_path / "logs"
    logs.mkdir()
    backup_log = logs / "backup.log"
    backup_log.write_text("2026-12-14T01:25:00Z lake: failed\n2026-12-14T01:25:01Z failed: lake bronze\n", "utf-8")
    os.utime(backup_log, (BACKUP_RUN, BACKUP_RUN))
    (logs / "deploy.log").write_text("app: deploy of 1234567 failed\napp: 1234567 deployed\n", encoding="utf-8")
    (tmp_path / "crontabs").mkdir()
    (tmp_path / "crontabs" / "owner").write_text(
        "# m h dom mon dow command\nMAILTO=owner\n"
        f"30 20 * * * timeout 5h /opt/backups/backup.sh all >>{backup_log} 2>&1\n"
        f"*/5 * * * * /opt/autodeploy/autodeploy.sh >> {logs / 'deploy.log'} 2>&1\n"
        "2-59/15 * * * * timeout 30m python3 /opt/autodeploy/secrets.py --token s3cret sync\n",
        encoding="utf-8",
    )
    (tmp_path / "crontabs" / "dokku").write_text(
        "PATH=/usr/local/bin:/usr/bin:/bin\n24 6 * * * dokku letsencrypt:auto-renew &>> /nowhere/letsencrypt.log\n"
        "15 3 * * * dokku cron:run shop --verbose\n",
        encoding="utf-8",
    )
    (tmp_path / "cron.d").mkdir()
    (tmp_path / "cron.d" / "e2scrub_all").write_text("30 3 * * 0 root test -e /run/systemd/system\n", "utf-8")
    (tmp_path / "cron.d" / "disk-watch").write_text(
        "SHELL=/bin/sh\n@hourly root systemd-cat -t disk-watch /usr/local/lib/disk-watch.sh 90\n", encoding="utf-8"
    )
    script = SCRIPT.read_text(encoding="utf-8")
    for constant, path in (
        (KEY_FILE, key),
        (SERVICES, tmp_path / "services"),
        (USER_CRONTABS, tmp_path / "crontabs"),
        (SYSTEM_CRONTABS, tmp_path / "cron.d"),
    ):
        script = script.replace(constant, str(path))
    (tmp_path / "apps-report.sh").write_text(script, encoding="utf-8")
    (tmp_path / "bin").mkdir()
    (tmp_path / "calls").mkdir()
    fakes = (
        ("dokku", FAKE_DOKKU),
        ("docker", FAKE_DOCKER),
        ("systemctl", FAKE_SYSTEMCTL),
        ("dpkg-query", FAKE_DPKG_QUERY),
        ("curl", FAKE_CURL),
    )
    for name, fake in fakes:
        (tmp_path / "bin" / name).write_text(fake, encoding="utf-8")
        (tmp_path / "bin" / name).chmod(0o755)
    return tmp_path


def report(server: Path, failing: str, certs: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(server / "apps-report.sh"), "mado"],
        capture_output=True,
        text=True,
        check=False,
        env={
            "PATH": f"{server / 'bin'}:{os.environ['PATH']}",
            "CALLS": str(server / "calls"),
            "DOKKU_FAILS": failing,
            "CERTS_RESULT": certs,
        },
    )


def sent(server: Path, path: str) -> object:
    return json.loads((server / "calls" / path).read_text(encoding="utf-8"))


@NEEDS_JQ
def test_the_report_puts_every_dokku_app_with_its_processes_usage_and_domains(server: Path) -> None:
    done = report(server, "", "exit-code")
    assert done.returncode == 0, done.stderr
    calls = server / "calls"
    assert (calls / "headers").read_text(encoding="utf-8") == "X-API-Key: upload-key\n" * 2
    assert (calls / "urls").read_text(encoding="utf-8").splitlines() == [
        "https://api.retrospeedlab.com/hosts/mado/apps",
        "https://api.retrospeedlab.com/hosts/mado/system",
    ]
    assert sent(server, "apps") == {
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


@NEEDS_JQ
def test_the_system_report_puts_databases_units_timers_and_cron_jobs_without_their_arguments(server: Path) -> None:
    done = report(server, "", "exit-code")
    assert done.returncode == 0, done.stderr
    system = sent(server, "system")
    assert isinstance(system, dict)
    assert system["services"] == [
        {
            "name": "shop-db",
            "plugin": "mysql",
            "running": False,
            "data_bytes": system["services"][0]["data_bytes"],
            "links": [],
        },
        {
            "name": "backend-db",
            "plugin": "postgres",
            "running": True,
            "data_bytes": system["services"][1]["data_bytes"],
            "links": ["backend", "shop"],
        },
    ]
    assert system["services"][1]["data_bytes"] >= 1000
    assert system["units"] == [
        {"name": "nginx", "state": "active", "enabled": True},
        {"name": "fail2ban", "state": "failed", "enabled": True},
        {"name": "redis-server", "state": "inactive", "enabled": False},
    ]
    assert system["timers"] == [
        {"name": "certs", "last_run": "2026-12-13T22:13:20Z", "result": "exit-code"},
        {"name": "fresh", "last_run": None, "result": "success"},
    ]
    assert system["jobs"] == [
        {"name": "dokku letsencrypt:auto-renew", "schedule": "24 6 * * *", "last_run": None, "failed": None},
        {"name": "dokku cron:run shop", "schedule": "15 3 * * *", "last_run": None, "failed": None},
        {"name": "backup.sh", "schedule": "30 20 * * *", "last_run": "2026-12-13T22:13:20Z", "failed": True},
        {
            "name": "autodeploy.sh",
            "schedule": "*/5 * * * *",
            "last_run": system["jobs"][3]["last_run"],
            "failed": False,
        },
        {"name": "secrets.py", "schedule": "2-59/15 * * * *", "last_run": None, "failed": None},
        {"name": "disk-watch.sh", "schedule": "@hourly", "last_run": None, "failed": None},
    ]
    assert "s3cret" not in json.dumps(system)


@NEEDS_JQ
def test_a_server_without_dokku_reports_no_apps_and_its_system(server: Path) -> None:
    (server / "bin" / "dokku").unlink()
    done = report(server, "", "exit-code")
    assert done.returncode == 0, done.stderr
    assert sent(server, "apps") == {"apps": []}
    system = sent(server, "system")
    assert isinstance(system, dict)
    assert system["units"][0] == {"name": "nginx", "state": "active", "enabled": True}


def test_a_failing_dokku_sends_no_report(server: Path) -> None:
    done = report(server, "yes", "exit-code")
    assert done.returncode != 0
    assert not (server / "calls" / "apps").exists()
    assert not (server / "calls" / "system").exists()


@NEEDS_JQ
@scenario("features/apps_report.feature", "A timer whose last run ended with <result> is reported as <reported>")
def test_a_timer_run_is_reported_with_its_result() -> None:
    pass


@given(parsers.parse("a timer whose service last ended with {result}"), target_fixture="result")
def ended_with(result: str) -> str:
    return result


@when("the server sends its system report", target_fixture="timers")
def sends_report(server: Path, result: str) -> list[dict[str, object]]:
    done = report(server, "", result)
    assert done.returncode == 0, done.stderr
    system = sent(server, "system")
    assert isinstance(system, dict)
    return cast(list[dict[str, object]], system["timers"])


@then(parsers.parse("the timer is reported as {reported}"))
def reported_as(timers: list[dict[str, object]], reported: str) -> None:
    assert timers[0] == {"name": "certs", "last_run": "2026-12-13T22:13:20Z", "result": reported}

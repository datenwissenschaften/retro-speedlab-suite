import shutil
import subprocess
from pathlib import Path

import pytest

DISK = Path(__file__).parents[2] / "deploy" / "disk"
REPORT = Path(__file__).parents[2] / "deploy" / "autodeploy" / "report.sh"
STATE = "/var/lib/disk-watch"
PUSH_URL = "https://status.example.com/api/push/token?status=up&msg=OK"
DSN = "https://key@bugsink.example.com/7"
FAKE_DF = '#!/bin/sh\necho "df" >>"${CALLS}"\nprintf \'Use%% Mounted on\\n%s\\n\' "${DISKS}"\n'
FAKE_CURL = '#!/bin/sh\necho "curl $*" >>"${CALLS}"\n'
FAKE_REPORT = 'report_event() { echo "report $1 $2 $3 $4: $5" >>"${CALLS}"; }'


@pytest.fixture
def server(tmp_path: Path) -> Path:
    script = (DISK / "disk-watch.sh").read_text(encoding="utf-8").replace(STATE, str(tmp_path / "state"))
    (tmp_path / "disk-watch.sh").write_text(script, encoding="utf-8")
    shutil.copy(REPORT, tmp_path / REPORT.name)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "push-url").write_text(PUSH_URL + "\n", encoding="utf-8")
    (tmp_path / "state" / "dsn").write_text(DSN + "\n", encoding="utf-8")
    (tmp_path / "bin").mkdir()
    for name, fake in (("df", FAKE_DF), ("curl", FAKE_CURL)):
        (tmp_path / "bin" / name).write_text(fake, encoding="utf-8")
        (tmp_path / "bin" / name).chmod(0o755)
    return tmp_path


def watch(server: Path, disks: str, *arguments: str) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    calls = server / "calls"
    script = f'source "{server / "disk-watch.sh"}"\n{FAKE_REPORT}\ntrap finish EXIT\nmain "$@"'
    done = subprocess.run(
        ["bash", "-c", script, "-", *arguments],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": f"{server / 'bin'}:/usr/bin:/bin", "CALLS": str(calls), "DISKS": disks},
    )
    return done, calls.read_text(encoding="utf-8").splitlines() if calls.is_file() else []


def push(status: str, message: str) -> str:
    query = f"--data-urlencode status={status} --data-urlencode msg={message}"
    return f"curl --fail --silent --show-error --output /dev/null --max-time 15 --get {query} {PUSH_URL.split('?')[0]}"


def test_every_disk_under_the_threshold_pushes_up(server: Path) -> None:
    done, calls = watch(server, " 42% /\n 84% /var/lib/docker", "main")
    assert done.returncode == 0
    assert calls == ["df", push("up", "every disk is under 85%")]


def test_a_full_disk_pushes_down_with_its_mount_on_the_second_sample_in_a_row(server: Path) -> None:
    first, calls = watch(server, " 42% /\n 87% /mnt/data disk", "home-lab")
    assert first.returncode == 0
    assert calls == ["df", push("up", "home-lab: /mnt/data disk 87% for one sample")]
    second, calls = watch(server, " 42% /\n 86% /mnt/data disk", "home-lab")
    assert second.returncode == 0
    assert calls[2:] == ["df", push("down", "home-lab: /mnt/data disk 86%")]


def test_a_deploy_peak_of_one_sample_never_pushes_down(server: Path) -> None:
    runs = [watch(server, disks, "main") for disks in (" 88% /mnt/data", " 79% /mnt/data", " 88% /mnt/data")]
    assert [done.returncode for done, _ in runs] == [0, 0, 0]
    assert runs[-1][1] == [
        "df",
        push("up", "main: /mnt/data 88% for one sample"),
        "df",
        push("up", "every disk is under 85%"),
        "df",
        push("up", "main: /mnt/data 88% for one sample"),
    ]


def test_a_critical_disk_is_reported_to_bugsink_on_its_first_sample(server: Path) -> None:
    done, calls = watch(server, " 91% /\n 87% /var/lib/docker", "main")
    assert done.returncode == 0
    assert calls == [
        "df",
        push("up", "main: / 91%; /var/lib/docker 87% for one sample"),
        f"report {DSN} disk_full main Disk almost full: Disks of main at 90% or more: / 91%",
    ]


def test_without_the_server_name_the_watch_fails_before_reading_a_disk(server: Path) -> None:
    done, calls = watch(server, " 42% /")
    assert done.returncode != 0
    assert "pass the server name" in done.stderr
    assert calls == [push("down", "disk-watch.sh failed with exit code 1, see journalctl -t disk-watch")]

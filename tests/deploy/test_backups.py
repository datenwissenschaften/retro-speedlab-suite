import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest

BACKUPS = Path(__file__).parents[2] / "deploy" / "backups"
REPORT = Path(__file__).parents[2] / "deploy" / "autodeploy" / "report.sh"
HOUR_SECONDS = 60 * 60
DAY_SECONDS = 24 * HOUR_SECONDS
STALE_SECONDS = 40 * DAY_SECONDS


@pytest.fixture
def home(tmp_path: Path) -> Path:
    for script in ("backup.sh", "restic.sh"):
        shutil.copy(BACKUPS / script, tmp_path / script)
    shutil.copy(REPORT, tmp_path / REPORT.name)
    return tmp_path


def call(home: Path, command: str) -> str:
    script = f'source "{home / "backup.sh"}"\n{command}'
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=True).stdout.strip()


def test_no_restore_test_yet_is_down(home: Path) -> None:
    assert call(home, "restore_status") == "down no restore test has run yet"


@pytest.mark.parametrize(
    ("result", "age_seconds", "status"),
    [
        ("ok 2026-11-01", 0, "up ok 2026-11-01"),
        ("failed 2026-11-01", 0, "down failed 2026-11-01"),
        ("ok 2026-09-01", STALE_SECONDS, "down the last restore test is older than 35 days"),
    ],
)
def test_the_restore_monitor_follows_the_last_restore_test(
    home: Path, result: str, age_seconds: int, status: str
) -> None:
    stamp = home / ".restore-test"
    stamp.write_text(result + "\n", encoding="utf-8")
    moment = time.time() - age_seconds
    os.utime(stamp, (moment, moment))
    assert call(home, "restore_status") == status


def test_a_scheduled_run_has_until_just_before_the_next_one(home: Path) -> None:
    started = int(call(home, "date -u -d '2026-12-08 20:30' +%s"))
    clock = (
        'date() { case "$*" in *today*) command date -u -d "2026-12-08 ${3#* }" +%s ;; '
        f'*tomorrow*) command date -u -d "2026-12-09 ${{3#* }}" +%s ;; *) echo {started} ;; esac; }}; '
    )
    left = int(call(home, f'{clock}seconds_left "$(next_deadline)"'))
    assert DAY_SECONDS - HOUR_SECONDS < left < DAY_SECONDS


def test_a_step_after_the_deadline_has_no_time_left(home: Path) -> None:
    assert int(call(home, "seconds_left $(($(date -u +%s) - 60))")) <= 0


@pytest.mark.parametrize("step", ["videos", "vaultwarden"])
def test_main_is_never_reached_without_the_steps_read_only_key(home: Path, step: str) -> None:
    calls = home / "calls"
    command = f'rsync() {{ echo rsync >>"{calls}"; }}; ssh() {{ echo ssh >>"{calls}"; }}; backup_{step}'
    script = f'source "{home / "backup.sh"}"\n{command}'
    done = subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=False)
    assert done.returncode != 0
    assert f"{step}.key is missing" in done.stderr
    assert not calls.exists()


@pytest.mark.parametrize("unlocked", [0, 1])
def test_a_run_first_removes_the_stale_locks_a_killed_step_left_and_never_the_live_ones(
    home: Path, unlocked: int
) -> None:
    calls = home / "calls"
    (home / "monitors.env").write_text("BACKUP_PUSH_URL=up\nRESTORE_PUSH_URL=restore\n", encoding="utf-8")
    stubs = (
        f'restic() {{ echo "restic $*" >>"{calls}"; return {unlocked}; }}; '
        f'run_step() {{ echo "step $1" >>"{calls}"; }}; push() {{ :; }}; '
    )
    script = f'source "{home / "backup.sh"}"\n{stubs}main'

    subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=True)

    recorded = calls.read_text(encoding="utf-8").splitlines()
    assert recorded[0] == "restic unlock"
    assert recorded[1:7] == [
        "step postgres",
        "step vaultwarden",
        "step masters",
        "step videos",
        "step lake",
        "step bronze",
    ]


def test_the_brand_masters_are_archived_from_the_suite_mirror(home: Path, tmp_path: Path) -> None:
    source = tmp_path / "suite"
    for path in ("web/site/public/images/branding/logo.svg", "web/site/public/images/brand-kit/kit.txt", "README.md"):
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(path, encoding="utf-8")
    git = ("git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-C", str(source))
    for command in (("init", "--quiet", "--initial-branch=main"), ("add", "."), ("commit", "--quiet", "-m", "x")):
        subprocess.run([*git, *command], check=True)
    speedlab = tmp_path / "speedlab"
    mirror = speedlab / "autodeploy" / "retro-speedlab-suite.git"
    subprocess.run(["git", "clone", "--quiet", "--bare", str(source), str(mirror)], check=True)
    for script in ("backup.sh", "restic.sh"):
        text = (home / script).read_text(encoding="utf-8")
        text = text.replace("{{SPEEDLAB_DIR}}", str(speedlab)).replace("{{FASTDATA_DIR}}", str(tmp_path / "fast"))
        (home / script).write_text(text, encoding="utf-8")

    archived = call(home, 'restic_backup() { cd "$2" && find . -type f | sort; }; backup_masters').splitlines()

    assert archived == ["./web/site/public/images/brand-kit/kit.txt", "./web/site/public/images/branding/logo.svg"]


def test_the_monthly_restore_test_reads_a_bronze_table_from_the_bronze_backup(home: Path, tmp_path: Path) -> None:
    shutil.copy(BACKUPS / "restore-test.sh", home / "restore-test.sh")
    calls = tmp_path / "calls"
    stubs = (
        f'restic() {{ echo "restic $*" >>"{calls}"; }}; '
        f'sudo() {{ echo "sudo $*" >>"{calls}"; [[ "$*" != *python* ]] || echo 3; }}; '
    )
    script = f'source "{home / "restore-test.sh"}"\n{stubs}restore_delta "{tmp_path}"'

    said = subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=True).stdout

    [restored] = [call for call in calls.read_text(encoding="utf-8").splitlines() if call.startswith("restic")]
    assert "--tag bronze" in restored and restored.endswith("/bronze/bronze/source_watermarks")
    assert "bronze.source_watermarks restored and read with 3 rows" in said

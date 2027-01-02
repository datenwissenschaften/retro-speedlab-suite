import shutil
import subprocess
from pathlib import Path

import pytest

VAULTWARDEN = Path(__file__).parents[2] / "deploy" / "vaultwarden"
REPORT = Path(__file__).parents[2] / "deploy" / "autodeploy" / "report.sh"
SERVER_PATHS = ("/var/lib/vaultwarden-ops", "/opt/vaultwarden/data", "/var/log/fail2ban.log")
CURRENT = "1.37.5"
NEWER = "1.38.0"
PINNED = f"vaultwarden/server:{CURRENT}-alpine@sha256:old"
PINNED_NEWER = f"vaultwarden/server:{NEWER}-alpine@sha256:new"
UPDATE_FAKES = """
dokku() {
    echo "dokku $*" >>"${CALLS}"
    case "$1" in git:report) echo "${DEPLOYED}" ;; git:from-image) DEPLOYED="$3" ;; esac
}
released() { echo "${LATEST}"; }
docker() {
    echo "docker $*" >>"${CALLS}"
    [[ "$1" != image ]] || echo "vaultwarden/server@sha256:new"
}
healthy() { [[ "$1" != "${BROKEN}" ]]; }
back_up() { echo backup.tar; }
tar() { :; }
alert() { echo "alert $1 $3" >>"${CALLS}"; }
"""
WATCH_FAKES = """
journalctl() { printf '%s\\n' "${LOG}"; }
sqlite3() { echo "${DEVICES}"; }
alert() { echo "alert $1 $3" >>"${CALLS}"; }
heartbeat() { echo "heartbeat $1" >>"${CALLS}"; }
"""
FAILED_LOGIN = (
    "[2026-11-26 10:10:42.629][vaultwarden::api::identity][ERROR] Username or password is incorrect. Try again. "
    "IP: 198.51.100.7. Username: someone@example.com."
)
ADMIN_LOGIN = "[2026-11-26 10:11:00.000][response][INFO] (post_admin_login) POST /admin/ x-www-form => 303 See Other"
BAN = "2026-11-26 10:25:00,001 fail2ban.actions [1]: NOTICE  [vaultwarden] Ban 198.51.100.7"
SINCE = 1795688400
UNTIL_AFTER_THE_BAN = 1795689000


@pytest.fixture
def server(tmp_path: Path) -> Path:
    for script in VAULTWARDEN.glob("*.sh"):
        text = script.read_text(encoding="utf-8")
        for path in SERVER_PATHS:
            text = text.replace(path, str(tmp_path / Path(path).name))
        (tmp_path / script.name).write_text(text, encoding="utf-8")
    shutil.copy(REPORT, tmp_path / REPORT.name)
    (tmp_path / "vaultwarden-ops").mkdir()
    (tmp_path / "data").mkdir()
    return tmp_path


def run(server: Path, script: str, fakes: str, environment: dict[str, str]) -> tuple[int, list[str]]:
    calls = server / "calls"
    done = subprocess.run(
        ["bash", "-c", f'source "{server / script}"\n{fakes}\ntrap finish EXIT\nmain'],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": "/usr/bin:/bin", "CALLS": str(calls), **environment},
    )
    return done.returncode, calls.read_text(encoding="utf-8").splitlines() if calls.is_file() else []


def update(server: Path, latest: str, broken: str) -> tuple[int, list[str]]:
    environment = {"DEPLOYED": PINNED, "LATEST": latest, "BROKEN": broken}
    return run(server, "update.sh", UPDATE_FAKES, environment)


@pytest.mark.parametrize("latest", [CURRENT, "1.36.0"])
def test_no_newer_release_changes_nothing(server: Path, latest: str) -> None:
    status, calls = update(server, latest, "")
    assert status == 0
    assert all("git:from-image" not in call and "alert" not in call for call in calls)


def test_a_healthy_release_is_deployed(server: Path) -> None:
    status, calls = update(server, NEWER, "")
    assert status == 0
    assert f"docker pull --quiet vaultwarden/server:{NEWER}-alpine" in calls
    assert f"dokku git:from-image vault {PINNED_NEWER}" in calls
    assert not [call for call in calls if call.startswith("alert")]


def test_an_unhealthy_release_rolls_back_and_alerts_once(server: Path) -> None:
    status, calls = update(server, NEWER, NEWER)
    assert status == 1
    restored = calls.index("dokku ps:stop vault")
    assert calls[restored + 1 :] == [
        "dokku git:report vault --git-source-image",
        f"dokku git:from-image vault {PINNED}",
        f"alert vaultwarden_update_failed Failed while updating from {CURRENT} to {NEWER}; "
        f"{CURRENT} and its database are back.",
    ]


def test_an_unreadable_release_alerts(server: Path) -> None:
    status, calls = update(server, "<html>", "")
    assert status == 1
    assert calls[-1] == "alert vaultwarden_update_failed Failed while checking for a release."


def test_the_watch_aggregates_logins_bans_and_devices(server: Path) -> None:
    (server / "vaultwarden-ops" / "since").write_text(str(SINCE), encoding="utf-8")
    (server / "fail2ban.log").write_text(BAN + "\n", encoding="utf-8")
    log = "\n".join([FAILED_LOGIN, FAILED_LOGIN, ADMIN_LOGIN])
    environment = {"LOG": log, "DEVICES": "Firefox (type 10) of someone@example.com"}
    fake_now = f"date() {{ if [[ $* == '-u +%s' ]]; then echo {UNTIL_AFTER_THE_BAN}; else command date \"$@\"; fi; }}"
    status, calls = run(server, "watch.sh", WATCH_FAKES + fake_now, environment)
    assert status == 0
    assert calls == [
        "alert vaultwarden_admin_login 1 sign-in(s) to the admin page since 2026-11-26 10:20 UTC",
        "alert vaultwarden_failed_logins 2 failed login(s) since 2026-11-26 10:20 UTC; "
        "banned for an hour: 198.51.100.7",
        "alert vaultwarden_new_device Firefox (type 10) of someone@example.com",
        "heartbeat up",
    ]
    assert (server / "vaultwarden-ops" / "since").read_text(encoding="utf-8").strip() == str(UNTIL_AFTER_THE_BAN)


def test_a_failed_watch_pushes_down(server: Path) -> None:
    status, calls = run(server, "watch.sh", WATCH_FAKES, {"LOG": "", "DEVICES": ""})
    assert status != 0
    assert calls == ["heartbeat down"]

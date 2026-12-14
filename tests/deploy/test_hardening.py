import subprocess
import sys
from pathlib import Path

import pytest

HARDEN = Path(__file__).parents[2] / "deploy" / "hardening" / "harden.sh"
SERVER_PATHS = ("/etc/", "/var/log/")
HOME_NETWORK = "198.51.100.0/24"
PEERS = ("203.0.113.10", "203.0.113.20")
ALLOWED = (HOME_NETWORK, *PEERS)
WHITELISTED = "parser success, ignored by whitelist (RetroSpeedLab peer) 🟢"
NOT_WHITELISTED = "parser success 🟢"
FAKES = """
apt-get() { echo "apt-get $*" >>"${CALLS}"; }
curl() { echo "curl $*" >>"${CALLS}"; }
sh() { echo sh >>"${CALLS}"; touch "${REPOSITORY}"; }
systemctl() {
    case "$1" in is-active) [[ "${NGINX}" == active ]] ;; *) echo "systemctl $*" >>"${CALLS}" ;; esac
}
cscli() {
    case "$1 $2" in
    "collections list") printf 'name,status\\n'; sed 's/$/,enabled/' "${INSTALLED}" ;;
    "collections install") echo "cscli $*" >>"${CALLS}"; printf '%s\\n' "${@:3}" >>"${INSTALLED}" ;;
    "bouncers list") echo "cs-firewall-bouncer-1,2026-12-14T09:08:42Z,crowdsec-firewall-bouncer" ;;
    "explain --type") echo "${EXPLAIN}" ;;
    esac
}
fail2ban-client() {
    case "$1" in
    reload) echo "fail2ban-client reload" >>"${CALLS}" ;;
    get) echo "These IP addresses/networks are ignored:"; printf '|- %s\\n' ${IGNORED} ;;
    esac
}
nft() { :; }
"""


@pytest.fixture
def server(tmp_path: Path) -> Path:
    script = HARDEN.read_text(encoding="utf-8")
    for path in SERVER_PATHS:
        script = script.replace(path, f"{tmp_path}{path}")
    (tmp_path / "harden.sh").write_text(script, encoding="utf-8")
    (tmp_path / "etc" / "crowdsec" / "acquis.d").mkdir(parents=True)
    (tmp_path / "etc" / "fail2ban" / "jail.d").mkdir(parents=True)
    (tmp_path / "etc" / "apt" / "sources.list.d").mkdir(parents=True)
    (tmp_path / "var" / "log").mkdir(parents=True)
    (tmp_path / "installed").touch()
    return tmp_path


def harden(server: Path, nginx: str, ignored: tuple[str, ...], explain: str) -> tuple[int, str, list[str]]:
    calls = server / "calls"
    calls.unlink(missing_ok=True)
    done = subprocess.run(
        ["bash", "-c", f'source "{server / "harden.sh"}"\n{FAKES}\nmain "$@"', "-", *ALLOWED],
        capture_output=True,
        text=True,
        check=False,
        env={
            "PATH": f"{Path(sys.executable).parent}:/usr/bin:/bin",
            "CALLS": str(calls),
            "INSTALLED": str(server / "installed"),
            "NGINX": nginx,
            "IGNORED": " ".join(ignored),
            "EXPLAIN": explain,
        },
    )
    return done.returncode, done.stderr, calls.read_text(encoding="utf-8").splitlines() if calls.is_file() else []


def test_a_new_server_gets_crowdsec_with_the_bouncer_and_allows_every_peer(server: Path) -> None:
    status, _, calls = harden(server, "inactive", ALLOWED, WHITELISTED)
    assert status == 0
    assert "sh" in calls
    assert "apt-get install --yes --quiet --no-upgrade crowdsec-firewall-bouncer-nftables" in calls
    assert "cscli collections install crowdsecurity/linux crowdsecurity/sshd" in calls
    assert calls[-2:] == ["systemctl restart crowdsec", "fail2ban-client reload"]
    whitelist = (server / "etc/crowdsec/parsers/s02-enrich/retrospeedlab-allowlist.yaml").read_text(encoding="utf-8")
    assert all(f'"{entry}"' in whitelist for entry in ALLOWED)
    ignore = (server / "etc/fail2ban/jail.d/retrospeedlab-allowlist.local").read_text(encoding="utf-8")
    assert ignore == f"[DEFAULT]\nignoreip = 127.0.0.1/8 ::1 {' '.join(ALLOWED)}\n"


def test_the_crowdsec_repository_outranks_the_old_ubuntu_pro_package(server: Path) -> None:
    harden(server, "inactive", ALLOWED, WHITELISTED)
    pin = (server / "etc" / "apt" / "preferences.d" / "crowdsec").read_text(encoding="utf-8")
    assert "Pin: origin packagecloud.io" in pin
    assert "Pin-Priority: 600" in pin


def test_a_second_run_changes_nothing(server: Path) -> None:
    harden(server, "active", ALLOWED, WHITELISTED)
    status, _, calls = harden(server, "active", ALLOWED, WHITELISTED)
    assert status == 0
    assert all(call.startswith("apt-get install") for call in calls)


def test_a_server_with_nginx_also_watches_its_access_logs(server: Path) -> None:
    status, _, calls = harden(server, "active", ALLOWED, WHITELISTED)
    assert status == 0
    collections = "crowdsecurity/linux crowdsecurity/sshd crowdsecurity/nginx crowdsecurity/base-http-scenarios"
    assert f"cscli collections install {collections}" in calls
    assert (server / "etc/crowdsec/acquis.d/nginx.yaml").is_file()


def test_nginx_logs_already_read_are_not_read_twice(server: Path) -> None:
    (server / "etc/crowdsec/acquis.d/setup.nginx.yaml").write_text(
        f"filenames:\n  - {server}/var/log/nginx/*.log\n", encoding="utf-8"
    )
    harden(server, "active", ALLOWED, WHITELISTED)
    assert not (server / "etc/crowdsec/acquis.d/nginx.yaml").exists()


def test_without_auth_log_crowdsec_reads_sshd_from_the_journal(server: Path) -> None:
    harden(server, "inactive", ALLOWED, WHITELISTED)
    assert (server / "etc/crowdsec/acquis.d/ssh-journal.yaml").is_file()
    (server / "etc/crowdsec/acquis.d/ssh-journal.yaml").unlink()
    (server / "var/log/auth.log").touch()
    harden(server, "inactive", ALLOWED, WHITELISTED)
    assert not (server / "etc/crowdsec/acquis.d/ssh-journal.yaml").exists()


def test_the_hand_made_allowlist_is_replaced(server: Path) -> None:
    hand_made = server / "etc/fail2ban/jail.d/owner-home.local"
    hand_made.write_text("[DEFAULT]\nignoreip = 198.51.100.7\n", encoding="utf-8")
    status, _, _ = harden(server, "inactive", ALLOWED, WHITELISTED)
    assert status == 0
    assert not hand_made.exists()


@pytest.mark.parametrize(
    ("ignored", "explain", "message"),
    [
        (PEERS, WHITELISTED, f"fail2ban could ban {HOME_NETWORK}"),
        (ALLOWED, NOT_WHITELISTED, f"CrowdSec could ban {HOME_NETWORK}"),
    ],
)
def test_a_peer_that_could_be_banned_fails_the_run(
    server: Path, ignored: tuple[str, ...], explain: str, message: str
) -> None:
    status, stderr, _ = harden(server, "inactive", ignored, explain)
    assert status == 1
    assert message in stderr


def test_a_host_name_is_rejected_before_anything_changes(server: Path) -> None:
    calls = server / "calls"
    done = subprocess.run(
        ["bash", "-c", f'source "{server / "harden.sh"}"\n{FAKES}\nmain "$@"', "-", "jumphost.example.com"],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": "/usr/bin:/bin", "CALLS": str(calls)},
    )
    assert done.returncode == 1
    assert "without host bits" in done.stderr
    assert not calls.exists()

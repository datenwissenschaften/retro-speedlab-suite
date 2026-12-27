import shlex
import subprocess
from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then, when

scenarios("features/hardening_setup.feature")

SETUP = Path(__file__).parents[2] / "deploy" / "hardening" / "setup.sh"
HARDEN = "/usr/local/lib/hardening/harden.sh"
SERVERS = {"MAIN_SERVER": "mado", "RUNNER_SERVER": "kamado", "DATA_SERVER": "kura"}
ADDRESSES = {"mado": "203.0.113.10", "kamado": "203.0.113.20", "kura": "203.0.113.30"}
HOME_NETWORK = "198.51.100.0/24"
FAKE_SSH = """#!/usr/bin/env bash
case "$1" in
-G) awk -v alias="$2" '$1 == alias { print "hostname", $2 }' "${HOSTS}" ;;
*) cat >/dev/null; printf '%s\\n' "$*" >>"${CALLS}" ;;
esac
"""


@given("the servers Mado, Kamado and Kura resolve to their addresses", target_fixture="environment")
def servers_resolve(tmp_path: Path) -> dict[str, str]:
    ssh = tmp_path / "ssh"
    ssh.write_text(FAKE_SSH, encoding="utf-8")
    ssh.chmod(0o755)
    hosts = tmp_path / "hosts"
    hosts.write_text("".join(f"{alias} {address}\n" for alias, address in ADDRESSES.items()), encoding="utf-8")
    return {"PATH": f"{tmp_path}:/usr/bin:/bin", "HOSTS": str(hosts), "CALLS": str(tmp_path / "calls"), **SERVERS}


@given(parsers.parse("the environment {home} a home network"))
def home_network(environment: dict[str, str], home: str) -> None:
    if home == "still has":
        environment["HOME_NETWORK"] = HOME_NETWORK


@when("the setup hardens Kura", target_fixture="calls")
def setup_hardens(environment: dict[str, str]) -> list[str]:
    done = subprocess.run(
        ["bash", str(SETUP), "kura"], input="", capture_output=True, text=True, check=False, env=environment
    )
    assert done.returncode == 0, done.stderr
    return Path(environment["CALLS"]).read_text(encoding="utf-8").splitlines()


@then("the hardening script allows exactly the addresses of Mado, Kamado and Kura")
def allows_the_servers(calls: list[str]) -> None:
    command = shlex.split(calls[-1])
    assert command[:4] == ["kura", "sudo", "--non-interactive", HARDEN]
    assert command[4:] == list(ADDRESSES.values())

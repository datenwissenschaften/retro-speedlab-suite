import subprocess
from pathlib import Path

import pytest

HOOK = Path(__file__).parents[2] / "deploy" / "certs" / "nsd-hook.sh"
ZONES = "/etc/nsd/zones"
TODAY = "20261203"
NAME = "_acme-challenge.example.com."
VALUE = "MsijOYZxqyjGnFGwhjrhfg-Xgbl5r68WPda0J9EgqqI"
RECORD = f'_acme-challenge.example.com. 300 IN TXT "{VALUE}"'
ZONE = """$ORIGIN example.com.
$TTL 3600
@ IN SOA ns1.example.com. hostmaster.example.com. (
            {serial} ; serial
            3600 ; refresh
            900 ; retry
            604800 ; expire
            300 ; minimum
)
@ IN NS ns1.example.com.
* IN A 192.0.2.1
"""
FAKE = '#!/bin/sh\necho "$(basename "$0") $*" >>"${CALLS}"\nexit "${FAIL:-0}"\n'
FAKE_DATE = f"#!/bin/sh\necho {TODAY}\n"


@pytest.fixture
def server(tmp_path: Path) -> Path:
    (tmp_path / "zones").mkdir()
    script = HOOK.read_text(encoding="utf-8").replace(ZONES, str(tmp_path / "zones"))
    (tmp_path / "nsd-hook.sh").write_text(script, encoding="utf-8")
    (tmp_path / "bin").mkdir()
    for name, fake in (("nsd-checkzone", FAKE), ("nsd-control", FAKE), ("sleep", FAKE), ("date", FAKE_DATE)):
        (tmp_path / "bin" / name).write_text(fake, encoding="utf-8")
        (tmp_path / "bin" / name).chmod(0o755)
    return tmp_path


def zone(server: Path, name: str, serial: str) -> Path:
    file = server / "zones" / f"{name}.zone"
    file.write_text(ZONE.format(serial=serial).replace("example.com", name), encoding="utf-8")
    return file


def hook(server: Path, *arguments: str, fail: str = "0") -> tuple[subprocess.CompletedProcess[str], list[str]]:
    calls = server / "calls"
    calls.unlink(missing_ok=True)
    done = subprocess.run(
        ["bash", str(server / "nsd-hook.sh"), *arguments],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": f"{server / 'bin'}:/usr/bin:/bin", "CALLS": str(calls), "FAIL": fail},
    )
    return done, calls.read_text(encoding="utf-8").splitlines() if calls.is_file() else []


def serial(file: Path) -> str:
    return next(line.split()[0] for line in file.read_text(encoding="utf-8").splitlines() if "; serial" in line)


def test_present_adds_the_record_and_starts_today_s_serial(server: Path) -> None:
    file = zone(server, "example.com", "2026111102")
    original = file.read_text(encoding="utf-8")
    done, calls = hook(server, "present", NAME, VALUE)
    assert done.returncode == 0, done.stderr
    assert RECORD in file.read_text(encoding="utf-8").splitlines()
    assert serial(file) == f"{TODAY}00"
    assert calls[0].startswith("nsd-checkzone example.com ")
    assert calls[1:] == ["nsd-control reload example.com", "sleep 5"]
    assert (server / "zones" / "example.com.zone.before-wildcard-certs").read_text(encoding="utf-8") == original
    assert sorted(path.name for path in (server / "zones").iterdir()) == [
        "example.com.zone",
        "example.com.zone.before-wildcard-certs",
    ]


def test_present_twice_changes_nothing_and_cleanup_removes_the_record(server: Path) -> None:
    file = zone(server, "example.com", f"{TODAY}05")
    hook(server, "present", NAME, VALUE)
    assert serial(file) == f"{TODAY}06"
    done, calls = hook(server, "present", NAME, VALUE)
    assert done.returncode == 0 and calls == []
    done, calls = hook(server, "cleanup", NAME, VALUE)
    assert done.returncode == 0, done.stderr
    assert RECORD not in file.read_text(encoding="utf-8")
    assert serial(file) == f"{TODAY}07"
    assert calls[1:] == ["nsd-control reload example.com"]
    assert hook(server, "cleanup", NAME, VALUE)[1] == []


def test_the_longest_matching_zone_gets_the_record(server: Path) -> None:
    parent = zone(server, "example.com", "2026111102")
    child = zone(server, "lab.example.com", "2026111102")
    done, _ = hook(server, "present", "_acme-challenge.lab.example.com.", VALUE)
    assert done.returncode == 0, done.stderr
    assert "TXT" in child.read_text(encoding="utf-8") and "TXT" not in parent.read_text(encoding="utf-8")


def test_a_rejected_zone_stays_untouched_and_is_not_reloaded(server: Path) -> None:
    file = zone(server, "example.com", "2026111102")
    original = file.read_text(encoding="utf-8")
    done, calls = hook(server, "present", NAME, VALUE, fail="1")
    assert done.returncode != 0
    assert "nsd-checkzone rejected" in done.stderr
    assert file.read_text(encoding="utf-8") == original
    assert [call.split()[0] for call in calls] == ["nsd-checkzone"]
    assert sorted(path.name for path in (server / "zones").iterdir()) == ["example.com.zone"]


@pytest.mark.parametrize(
    "arguments",
    [("present", "_acme-challenge.other.org.", VALUE), ("present", NAME, 'x" ; evil'), ("renew", NAME, VALUE)],
)
def test_unknown_zones_values_and_actions_fail(server: Path, arguments: tuple[str, str, str]) -> None:
    zone(server, "example.com", "2026111102")
    done, calls = hook(server, *arguments)
    assert done.returncode != 0 and done.stderr.startswith("nsd-hook: ") and calls == []

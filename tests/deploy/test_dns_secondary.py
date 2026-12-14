import subprocess
from pathlib import Path

REWRITE = Path(__file__).parents[2] / "deploy" / "dns" / "zones-to-secondary.awk"
INCLUDE = 'include: "/etc/nsd/nsd.conf.d/*.conf"'
PATTERN = '    include-pattern: "to-secondary"'
CONFIG = """server:
    ip-address: 192.0.2.1
    zonesdir: "/etc/nsd/zones"
zone:
    name: "example.com"
    zonefile: "example.com.zone"
zone:
    name: "example.org"
    zonefile: "example.org.zone"
"""


def awk(config: str, *options: str) -> str:
    return subprocess.run(
        ["awk", *options, "-f", str(REWRITE)], input=config, capture_output=True, text=True, check=True
    ).stdout


def test_every_zone_notifies_and_transfers_to_the_secondary() -> None:
    lines = awk(CONFIG).splitlines()
    assert lines[0] == INCLUDE
    assert lines.count(PATTERN) == 2
    assert lines[lines.index('    zonefile: "example.org.zone"') + 1] == PATTERN


def test_a_second_rewrite_changes_nothing() -> None:
    once = awk(CONFIG)
    assert awk(once) == once


def test_the_zones_are_listed_for_the_secondary() -> None:
    assert awk(CONFIG, "-v", "list=1").split() == ["example.com", "example.org"]

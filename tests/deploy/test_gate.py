import re
from pathlib import Path

GATE = Path(__file__).parents[2] / "deploy" / "lake" / "gate"
LOCATION = re.compile(r"^location = (/_gate/\w+) \{$", re.MULTILINE)
SSO = "https://sso.retrospeedlab.com"


def locations(name: str) -> list[str]:
    return LOCATION.findall((GATE / name).read_text(encoding="utf-8"))


def test_the_remote_gate_answers_every_gate_location_the_local_one_does() -> None:
    assert locations("remote-gate.conf") == locations("gate.conf") == ["/_gate/check", "/_gate/enter", "/_gate/adopt"]


def test_the_remote_gate_asks_the_sign_in_over_https_with_a_verified_certificate() -> None:
    remote = (GATE / "remote-gate.conf").read_text(encoding="utf-8")
    assert re.findall(r"proxy_pass (\w+://[^/]+)/(\w+)", remote) == [(SSO, "check"), (SSO, "enter"), (SSO, "adopt")]
    assert "proxy_ssl_verify on;" in remote
    assert "proxy_cache owner_gate;" in remote
    assert "keys_zone=owner_gate:" in (GATE / "owner-gate.conf").read_text(encoding="utf-8")

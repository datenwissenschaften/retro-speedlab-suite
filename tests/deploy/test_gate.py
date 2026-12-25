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
    upstream = "https://$sso_host"
    assert re.findall(r"proxy_pass (\S+?)/(\w+)", remote) == [
        (upstream, "check"),
        (upstream, "enter"),
        (upstream, "adopt"),
    ]
    assert f"set $sso_host {SSO.removeprefix('https://')};" in remote
    assert "proxy_ssl_verify on;" in remote
    assert "proxy_cache owner_gate;" in remote
    assert "keys_zone=owner_gate:" in (GATE / "owner-gate.conf").read_text(encoding="utf-8")


def test_the_remote_gate_looks_up_the_sign_in_per_request_so_nginx_starts_without_dns() -> None:
    remote = (GATE / "remote-gate.conf").read_text(encoding="utf-8")
    assert re.search(r"^resolver \S+ valid=\d+s;$", remote, re.MULTILINE)
    assert "proxy_pass https://sso." not in remote


def test_the_tools_page_and_grafana_on_kura_answer_only_after_the_sign_in() -> None:
    for app, port in (("retro-speedlab-tools", 5000), ("retro-speedlab-grafana", 3000)):
        conf = (GATE / "apps" / f"{app}.conf").read_text(encoding="utf-8")
        assert conf.startswith("include /etc/nginx/gate/gate.conf;")
        assert conf.count("include /etc/nginx/gate/signed-in.conf;") == conf.count("proxy_pass ") == 1
        assert f"proxy_pass http://{app}-{port};" in conf


def test_nginx_retries_a_start_that_cannot_resolve_the_sign_in_host() -> None:
    restart = (GATE / "nginx-restart.conf").read_text(encoding="utf-8")
    assert "Restart=on-failure" in restart.splitlines()
    setup = (GATE.parent / "dokku" / "gate-setup.sh").read_text(encoding="utf-8")
    assert "/etc/systemd/system/nginx.service.d/restart.conf" in setup
    assert '"${GATE_FILES}/nginx-restart.conf" "${NGINX_RESTART}"' in setup

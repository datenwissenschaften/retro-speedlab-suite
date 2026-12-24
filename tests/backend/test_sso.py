import re
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from retrospeedlab.backend.highscores.discord_login import TOKEN_URL, USER_URL
from retrospeedlab.backend.main import app
from retrospeedlab.backend.sso.gate import SESSION_COOKIE

SSO = "https://sso.example.com"
TOOL = "https://tool.example.com"
FOREIGN_TOOL = "https://tool.example.org"
OWNER_ID = "1001"
GATE = {"X-Gate-Host": "tool.example.com", "X-Gate-Method": "GET"}
FOREIGN_GATE = {"X-Gate-Host": "tool.example.org", "X-Gate-Method": "GET"}


def sso_client() -> TestClient:
    return TestClient(app, base_url=SSO, follow_redirects=False)


def signed_in(discord_id: str, target: str) -> tuple[TestClient, httpx.Response]:
    client = sso_client()
    discord = urlsplit(client.get("/start", params={"rd": target}).headers["location"])
    state = parse_qs(discord.query)["state"][0]
    with respx.mock:
        respx.post(TOKEN_URL).respond(json={"access_token": "token"})
        respx.get(USER_URL).respond(
            json={"id": discord_id, "username": "owner", "global_name": "Owner", "avatar": None}
        )
        return client, client.get("/callback", params={"code": "code", "state": state})


def test_the_sign_in_page_sends_a_stranger_to_discord_and_back_to_the_tool() -> None:
    page = sso_client().get("/", params={"rd": f"{TOOL}/admin?tab=1"})
    assert page.status_code == 200
    assert "Sign in with Discord" in page.text
    assert page.headers["x-robots-tag"] == "noindex, nofollow"
    discord = parse_qs(urlsplit(sso_client().get("/start").headers["location"]).query)
    assert discord["redirect_uri"] == [f"{SSO}/callback"]
    assert discord["prompt"] == ["none"]


def test_the_sign_in_page_refuses_to_return_to_a_host_that_is_no_owner_tool() -> None:
    for target in ("https://evil.example.net/", "http://tool.example.com/", "https://x@tool.example.com/"):
        assert sso_client().get("/", params={"rd": target}).status_code == 400


def test_the_owner_gets_a_month_long_session_for_the_whole_domain() -> None:
    client, landed = signed_in(OWNER_ID, f"{TOOL}/admin")
    assert landed.headers["location"] == f"{TOOL}/admin"
    cookie = landed.headers["set-cookie"].lower()
    assert all(
        part in cookie for part in ("domain=example.com", "max-age=2592000", "httponly", "secure", "samesite=lax")
    )
    assert client.get("/check", headers=GATE).status_code == 204
    assert client.get("/", params={"rd": f"{TOOL}/admin"}).headers["location"] == f"{TOOL}/admin"


def test_another_discord_account_is_denied() -> None:
    client, landed = signed_in("2002", f"{TOOL}/admin")
    assert landed.headers["location"] == "/denied"
    assert SESSION_COOKIE not in client.cookies
    assert client.get("/check", headers=GATE).status_code == 401
    assert "This account has no access" in client.get("/denied").text


def test_a_callback_without_the_state_cookie_of_this_browser_signs_nobody_in() -> None:
    client = sso_client()
    discord = urlsplit(client.get("/start").headers["location"])
    stranger = sso_client().get("/callback", params={"code": "code", "state": parse_qs(discord.query)["state"][0]})
    assert stranger.headers["location"] == "/"
    assert SESSION_COOKIE not in stranger.headers.get_list("set-cookie")


def test_a_tool_on_another_domain_adopts_the_session_with_a_ticket() -> None:
    _, landed = signed_in(OWNER_ID, f"{FOREIGN_TOOL}/issues")
    adopt = urlsplit(landed.headers["location"])
    assert (adopt.hostname, adopt.path) == ("tool.example.org", "/_gate/adopt")
    tool = TestClient(app, base_url=SSO, follow_redirects=False)
    adopted = tool.get("/adopt", params=parse_qs(adopt.query), headers=FOREIGN_GATE)
    assert adopted.headers["location"] == f"{FOREIGN_TOOL}/issues"
    assert "domain=" not in adopted.headers["set-cookie"].lower()
    assert "samesite=none" in adopted.headers["set-cookie"].lower()
    assert tool.get("/check", headers=FOREIGN_GATE).status_code == 204
    assert tool.get("/adopt", params=parse_qs(adopt.query), headers=GATE).status_code == 400


def test_the_gate_sends_a_stranger_to_the_sign_in_page_and_lets_preflights_pass() -> None:
    entered = sso_client().get("/enter", headers={"X-Gate-Host": "tool.example.com", "X-Gate-Uri": "/a?b=1&c=2"})
    assert entered.headers["location"] == f"{SSO}/?rd=https%3A%2F%2Ftool.example.com%2Fa%3Fb%3D1%26c%3D2"
    assert sso_client().get("/check", headers=GATE).status_code == 401
    assert sso_client().get("/check", headers={**GATE, "X-Gate-Method": "OPTIONS"}).status_code == 204


def test_the_sign_in_host_is_not_indexed() -> None:
    assert sso_client().get("/robots.txt").text == "User-agent: *\nDisallow: /\n"


def test_a_day_old_session_is_renewed_for_another_month_on_use(monkeypatch: pytest.MonkeyPatch) -> None:
    client, _ = signed_in(OWNER_ID, f"{TOOL}/admin")
    assert "set-cookie" not in client.get("/check", headers=GATE).headers
    monkeypatch.setattr("retrospeedlab.backend.sso.router.REFRESH_SECONDS", -1)
    renewed = client.get("/check", headers=FOREIGN_GATE)
    assert renewed.status_code == 204
    assert "max-age=2592000" in renewed.headers["set-cookie"].lower()
    assert "domain=" not in renewed.headers["set-cookie"].lower()


def test_the_sign_in_page_loads_its_fonts_from_the_sign_in_host_and_never_from_google() -> None:
    page = sso_client().get("/").text
    assert "fonts.googleapis.com" not in page and "fonts.gstatic.com" not in page
    fonts = re.findall(r"url\('(/fonts/[\w-]+\.woff2)'\)", page)
    assert len(fonts) == 4
    for font in fonts:
        served = sso_client().get(font)
        assert served.status_code == 200
        assert served.headers["content-type"] == "font/woff2"
        assert served.content[:4] == b"wOF2"

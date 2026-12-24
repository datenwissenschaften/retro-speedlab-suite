from secrets import compare_digest, token_urlsafe
from typing import Annotated
from urllib.parse import urlencode, urlsplit

import httpx
from fastapi import FastAPI, Header, HTTPException, Request, Response, status
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse
from loguru import logger

from ..highscores.discord_login import authorize_url, signed_in_player
from .gate import Gate
from .page import FONTS, FONTS_PATH, NOINDEX, sign_in_page
from .settings import SsoSettings

STATE_COOKIE = "retro_speedlab_owner_state"
STATE_SALT = "state"
STATE_SECONDS = 600
STATE_BYTES = 32
REFRESH_SECONDS = 24 * 60 * 60
CALLBACK_PATH = "/callback"
DISCORD_PROMPT = "none"
PREFLIGHT = "OPTIONS"
DENIED = "This account has no access"
SIGNED_IN = "You are signed in"
ROBOTS = "User-agent: *\nDisallow: /\n"
WOFF2 = "font/woff2"
FONT_FILES = frozenset(path.name for path in FONTS.glob("*.woff2"))

GateHost = Annotated[str, Header(alias="X-Gate-Host")]
GateMethod = Annotated[str, Header(alias="X-Gate-Method")]
GateUri = Annotated[str, Header(alias="X-Gate-Uri")]


def target_of(gate: Gate, request: Request) -> str:
    if "rd" not in request.query_params:
        return ""
    target = request.query_params["rd"]
    if not gate.allowed(target):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The return address is not an owner tool")
    return target


def start_link(target: str) -> str:
    return f"/start?{urlencode({'rd': target})}" if target else "/start"


def landing(gate: Gate, target: str) -> RedirectResponse:
    return RedirectResponse(gate.destination(target) if target else "/", status_code=status.HTTP_303_SEE_OTHER)


def started_target(gate: Gate, request: Request) -> str | None:
    query = request.query_params
    if STATE_COOKIE not in request.cookies or "state" not in query:
        return None
    signed = gate.signed(request.cookies[STATE_COOKIE], STATE_SALT, STATE_SECONDS)
    if signed is None or not compare_digest(signed[0][0], query["state"]):
        return None
    return signed[0][1]


def sso_app(settings: SsoSettings, site: str) -> FastAPI:
    gate = Gate(settings)
    sso = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    callback_url = f"{settings.url}{CALLBACK_PATH}"

    @sso.get("/")
    def front(request: Request) -> Response:
        target = target_of(gate, request)
        if gate.session_age(request) is None:
            return sign_in_page(site, None, start_link(target))
        return landing(gate, target) if target else sign_in_page(site, SIGNED_IN, None)

    @sso.get("/denied")
    def denied() -> HTMLResponse:
        return sign_in_page(site, DENIED, start_link(""))

    @sso.get("/start")
    def start(request: Request) -> RedirectResponse:
        target = target_of(gate, request)
        state = token_urlsafe(STATE_BYTES)
        discord = authorize_url(settings.login, state, callback_url, DISCORD_PROMPT, None)
        response = RedirectResponse(discord, status_code=status.HTTP_303_SEE_OTHER)
        started = gate.sign([state, target], STATE_SALT)
        response.set_cookie(
            STATE_COOKIE, started, max_age=STATE_SECONDS, path=CALLBACK_PATH, secure=True, httponly=True, samesite="lax"
        )
        return response

    @sso.get(CALLBACK_PATH)
    async def callback(request: Request) -> RedirectResponse:
        target = started_target(gate, request)
        if target is None or "code" not in request.query_params:
            return RedirectResponse("/", status_code=status.HTTP_303_SEE_OTHER)
        try:
            player = await signed_in_player(settings.login, request.query_params["code"], callback_url, None)
        except httpx.HTTPError as error:
            detail = "Discord did not confirm the sign-in"
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail) from error
        if player.discord_id != settings.owner_id:
            logger.warning(f"The Discord account {player.discord_id} has no access to the owner tools")
            response = RedirectResponse("/denied", status_code=status.HTTP_303_SEE_OTHER)
        else:
            response = landing(gate, target)
            gate.keep_session(response, settings.host)
        response.delete_cookie(STATE_COOKIE, path=CALLBACK_PATH, secure=True, httponly=True, samesite="lax")
        return response

    @sso.get("/check")
    def check(request: Request, host: GateHost, method: GateMethod) -> Response:
        if method == PREFLIGHT:
            return Response(status_code=status.HTTP_204_NO_CONTENT)
        age = gate.session_age(request)
        if age is None:
            return Response(status_code=status.HTTP_401_UNAUTHORIZED)
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
        if age > REFRESH_SECONDS:
            gate.keep_session(response, host)
        return response

    @sso.get("/enter")
    def enter(host: GateHost, uri: GateUri) -> RedirectResponse:
        address = f"{settings.url}/?{urlencode({'rd': f'https://{host}{uri}'})}"
        return RedirectResponse(address, status_code=status.HTTP_302_FOUND)

    @sso.get("/adopt")
    def adopt(request: Request, host: GateHost) -> RedirectResponse:
        target = target_of(gate, request)
        if "ticket" not in request.query_params or urlsplit(target).hostname != host:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="The sign-in ticket is not for this tool"
            )
        if gate.ticket_host(request.query_params["ticket"]) != host:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The sign-in ticket expired")
        response = RedirectResponse(target, status_code=status.HTTP_303_SEE_OTHER)
        gate.keep_session(response, host)
        return response

    @sso.get("/robots.txt")
    def robots() -> PlainTextResponse:
        return PlainTextResponse(ROBOTS, headers=NOINDEX)

    @sso.get(f"{FONTS_PATH}/{{name}}")
    def font(name: str) -> FileResponse:
        if name not in FONT_FILES:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No such font")
        return FileResponse(FONTS / name, media_type=WOFF2)

    return sso

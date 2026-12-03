import hashlib
import re
import time
from base64 import urlsafe_b64encode
from dataclasses import dataclass
from secrets import compare_digest, token_urlsafe
from typing import Annotated

import httpx
from cachetools import TTLCache
from fastapi import APIRouter, Depends, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import API_URL, WWW_URL
from retrospeedlab.console import CONSOLE_URL

from ..database import get_session
from ..highscores.discord_login import authorize_url, signed_in_player
from ..sso.page import sign_in_page
from .model import OpsProposal
from .ops import APPROVE, DENY, ENABLE, owner_decided
from .settings import DecisionSettings

DECISION = re.compile(r"(?:approve|deny)_[0-9a-f]{8}|enable_[0-9a-f]{16}")
CALLBACK_PATH = "/maintainer/decisions/discord"
CALLBACK_URL = f"{API_URL}{CALLBACK_PATH}"
DECIDED_URL = f"{CONSOLE_URL}/?decided={{component}}"
LOGIN_COOKIE = "retro_speedlab_decision"
LOGIN_SECONDS = 600
PENDING_LOGINS = 16
TOKEN_BYTES = 32
VERIFIER_BYTES = 48
# Discord asks on every decision, so an earlier consent never decides a step on its own
PROMPT = "consent"
VERBS = {APPROVE: "Approve", DENY: "Deny"}
DECISION_FAILURES = (httpx.HTTPError, ValueError, KeyError)
NOT_STARTED = "This sign-in did not start in this browser. Open the decision from the console again."
NOT_OWNER = "Only the owner decides the steward's steps."
UNCONFIRMED = "Discord did not confirm the sign-in. Open the decision from the console again."

SessionDependency = Annotated[Session, Depends(get_session)]


@dataclass(slots=True, frozen=True)
class Login:
    state: str
    verifier: str
    component: str


def challenge_of(verifier: str) -> str:
    return urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")


# the page names the step from the backend's own record, never from what the link says
def question(session: Session, component: str) -> str | None:
    if component.startswith(ENABLE):
        return f"Enable the ops table of commit {component.removeprefix(ENABLE)} on every host it names?"
    verb = APPROVE if component.startswith(APPROVE) else DENY
    proposal = component.removeprefix(verb)
    proposed = session.scalars(select(OpsProposal).where(OpsProposal.proposal == proposal)).one_or_none()
    return None if proposed is None else f"{VERBS[verb]} `{proposed.words}` on {proposed.host}?"


def page(note: str, action: str | None, code: int) -> HTMLResponse:
    shown = sign_in_page(WWW_URL, note, action)
    shown.status_code = code
    return shown


def decided(session: Session, component: str) -> str:
    reply = owner_decided(session, component, int(time.time()))
    session.commit()
    return reply


def decisions_router(settings: DecisionSettings) -> APIRouter:
    router = APIRouter(prefix="/maintainer/decisions", tags=["maintainer"], include_in_schema=False)
    logins: TTLCache[str, Login] = TTLCache(maxsize=PENDING_LOGINS, ttl=LOGIN_SECONDS)

    def started(request: Request) -> Login | None:
        query = request.query_params
        if LOGIN_COOKIE not in request.cookies or "code" not in query or "state" not in query:
            return None
        login = logins.pop(request.cookies[LOGIN_COOKIE], None)
        return login if login is not None and compare_digest(login.state, query["state"]) else None

    @router.get("/discord")
    async def signed_in(request: Request, session: SessionDependency) -> Response:
        login = started(request)
        if login is None:
            return page(NOT_STARTED, None, status.HTTP_400_BAD_REQUEST)
        try:
            player = await signed_in_player(settings.login, request.query_params["code"], CALLBACK_URL, login.verifier)
        except httpx.HTTPError as error:
            logger.warning(f"Maintainer: Discord did not confirm the sign-in for {login.component}: {error!r}")
            return page(UNCONFIRMED, None, status.HTTP_502_BAD_GATEWAY)
        if player.discord_id != settings.owner_id:
            logger.warning(f"Maintainer: Discord user {player.discord_id} may not decide {login.component}")
            return page(NOT_OWNER, None, status.HTTP_403_FORBIDDEN)
        try:
            reply = await run_in_threadpool(decided, session, login.component)
        except DECISION_FAILURES as error:
            logger.warning(f"Maintainer: {login.component} changed nothing: {error!r}")
            return page(f"Nothing changed: {error}", None, status.HTTP_409_CONFLICT)
        logger.info(f"Maintainer: the owner decided {login.component}: {reply}")
        response = RedirectResponse(DECIDED_URL.format(component=login.component), status.HTTP_303_SEE_OTHER)
        response.delete_cookie(LOGIN_COOKIE, path=CALLBACK_PATH, secure=True, httponly=True, samesite="lax")
        return response

    @router.get("/{component}")
    def decision(component: str, session: SessionDependency) -> HTMLResponse:
        asked = question(session, component) if DECISION.fullmatch(component) else None
        if asked is None:
            return page(f"No step waits for {component}.", None, status.HTTP_404_NOT_FOUND)
        key, state, verifier = token_urlsafe(TOKEN_BYTES), token_urlsafe(TOKEN_BYTES), token_urlsafe(VERIFIER_BYTES)
        logins[key] = Login(state, verifier, component)
        discord = authorize_url(settings.login, state, CALLBACK_URL, PROMPT, challenge_of(verifier))
        response = page(asked, discord, status.HTTP_200_OK)
        response.set_cookie(
            LOGIN_COOKIE, key, max_age=LOGIN_SECONDS, path=CALLBACK_PATH, secure=True, httponly=True, samesite="lax"
        )
        return response

    return router

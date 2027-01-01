import asyncio
from secrets import token_urlsafe
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from sqlalchemy.orm import Session

from retrospeedlab.addresses import GAMES_URL, WWW_URL

from ..database import get_session
from ..games.collection import collection, known_game
from ..highscores.discord_login import authorize_url, signed_in_player
from ..highscores.model import ReachedRun, VerifiedRun
from ..highscores.router import DISCORD_PROMPT, REDIRECT_URI, STATE_BYTES, client_address
from ..highscores.saving import Claims, saved_level, saved_run
from ..highscores.settings import DiscordLogin
from ..seasons.champion import theme_to_pick
from ..tech_stack.collection import CollectionFile
from .bests import personal_bests
from .identity import OptionalPlayer, SignedInPlayer
from .model import Player, PlayerChoices, PlayerProfile
from .session import CALLBACK_PATH, PlayerSessions
from .store import chosen, forgotten, signed_up

SIGN_INS = parse("20/hour")

SessionDependency = Annotated[Session, Depends(get_session)]
Collection = Annotated[CollectionFile, Depends(collection)]


async def saved_claim(session: Session, run: VerifiedRun | ReachedRun, player: Player) -> str:
    if isinstance(run, ReachedRun):
        reached = await asyncio.to_thread(saved_level, session, run, player)
        return f"level={reached.outcome}&reached={reached.level}"
    saved = await asyncio.to_thread(saved_run, session, run, player, await known_game(run.game))
    return f"highscore={saved.outcome}&place={saved.place}&run={saved.run}"


def players_router(login: DiscordLogin, sessions: PlayerSessions, claims: Claims) -> APIRouter:
    players = APIRouter(tags=["players"])
    limiter = MovingWindowRateLimiter(MemoryStorage())

    def profile(session: Session, player: Player, published: CollectionFile) -> PlayerProfile:
        return PlayerProfile(
            id=player.id,
            name=player.name,
            board_name=player.board_name,
            avatar_url=player.avatar_url,
            show_name=player.show_name,
            analytics=player.analytics,
            analytics_id=sessions.analytics_id(player.discord_id) if player.analytics else None,
            since=player.created,
            bests=personal_bests(session, player, published.games),
            theme_to_pick=theme_to_pick(session, player.discord_id),
        )

    @players.get("/auth/discord/login")
    def start(request: Request, rd: str) -> RedirectResponse:
        if not limiter.hit(SIGN_INS, "sign-in", client_address(request)):
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many sign-ins; try later")
        if not sessions.allowed_target(rd):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The return address is not ours")
        state = token_urlsafe(STATE_BYTES)
        response = RedirectResponse(
            authorize_url(login, state, REDIRECT_URI, DISCORD_PROMPT, None), status.HTTP_303_SEE_OTHER
        )
        sessions.start(response, state, rd)
        return response

    @players.get(CALLBACK_PATH)
    async def callback(request: Request, session: SessionDependency) -> RedirectResponse:
        query = request.query_params
        claim = query["state"] if "state" in query and query["state"] in claims else None
        target = sessions.started_target(request)
        if target is None:
            return RedirectResponse(f"{GAMES_URL}/#highscore=expired" if claim else f"{WWW_URL}/me")
        if "code" not in query:
            return RedirectResponse(f"{target}#highscore=cancelled" if claim else target)
        try:
            discord = await signed_in_player(login, query["code"], REDIRECT_URI, None)
        except httpx.HTTPError as error:
            detail = "Discord did not confirm the sign-in"
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail) from error
        player = await asyncio.to_thread(signed_up, session, discord)
        if claim is not None:
            if claim not in claims:
                return RedirectResponse(f"{GAMES_URL}/#highscore=expired")
            target = f"{target}#{await saved_claim(session, claims.pop(claim), player)}"
        response = RedirectResponse(target)
        sessions.keep(response, player.discord_id)
        sessions.end_start(response)
        return response

    @players.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
    def logout(_: OptionalPlayer) -> Response:
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
        sessions.forget(response)
        return response

    @players.get("/players/me")
    def me(player: OptionalPlayer, session: SessionDependency, published: Collection) -> PlayerProfile | None:
        return None if player is None else profile(session, player, published)

    @players.put("/players/me")
    def choose(
        choices: PlayerChoices, player: SignedInPlayer, session: SessionDependency, published: Collection
    ) -> PlayerProfile:
        chosen(session, player, choices)
        return profile(session, player, published)

    @players.delete("/players/me", status_code=status.HTTP_204_NO_CONTENT)
    def delete_me(player: SignedInPlayer, session: SessionDependency) -> Response:
        forgotten(session, player)
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
        sessions.forget(response)
        return response

    return players

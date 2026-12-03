from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from retrospeedlab.addresses import GAMES_URL, WWW_URL

from ..config import DISCORD_LOGIN, PLAYER_SESSION_KEY
from ..database import get_session, utc_now
from .model import Player
from .session import RENEW_SECONDS, PlayerSessions
from .store import player_of


def cookie_domain(url: str) -> str:
    host = urlsplit(url).hostname
    if host is None:
        raise ValueError(f"GAMES_URL names no host: {url}")
    return host.split(".", 1)[1]


SESSIONS = (
    None
    if DISCORD_LOGIN is None
    else PlayerSessions(PLAYER_SESSION_KEY, (WWW_URL, GAMES_URL), cookie_domain(GAMES_URL))
)


def player_sessions() -> PlayerSessions:
    if SESSIONS is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Signing in is off")
    return SESSIONS


Sessions = Annotated[PlayerSessions, Depends(player_sessions)]


def optional_player(
    request: Request, response: Response, session: Annotated[Session, Depends(get_session)], sessions: Sessions
) -> Player | None:
    signed = sessions.session(request)
    if signed is None:
        return None
    if request.method != "GET" and not sessions.same_site_origin(request):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This request comes from another site")
    player = player_of(session, signed[0])
    if player is None:
        sessions.forget(response)
        return None
    if signed[1] > RENEW_SECONDS:
        sessions.keep(response, player.discord_id)
        player.last_seen = utc_now()
        session.commit()
    return player


OptionalPlayer = Annotated[Player | None, Depends(optional_player)]


def required_player(player: OptionalPlayer) -> Player:
    if player is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in with Discord first")
    return player


SignedInPlayer = Annotated[Player, Depends(required_player)]

import hashlib
import hmac
from datetime import UTC, datetime
from secrets import compare_digest
from typing import Any
from urllib.parse import urlsplit

from fastapi import Request, Response
from itsdangerous import BadSignature, URLSafeTimedSerializer

SESSION_COOKIE = "retro_speedlab_player"
SESSION_SALT = "player-session"
SESSION_SECONDS = 180 * 24 * 60 * 60
RENEW_SECONDS = 24 * 60 * 60
START_COOKIE = "retro_speedlab_sign_in"
START_SALT = "player-sign-in"
START_SECONDS = 30 * 60
CALLBACK_PATH = "/auth/discord/callback"
ANALYTICS_KEY = b"umami-visitor"


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


class PlayerSessions:
    def __init__(self, secret: bytes, origins: tuple[str, ...], cookie_domain: str) -> None:
        self.signer = URLSafeTimedSerializer(secret)
        self.analytics_key = hmac.new(secret, ANALYTICS_KEY, hashlib.sha256).digest()
        self.origins = frozenset(origin_of(origin) for origin in origins)
        self.cookie_domain = cookie_domain

    def signed(self, request: Request, cookie: str, salt: str, max_age: int) -> tuple[Any, datetime] | None:
        if cookie not in request.cookies:
            return None
        try:
            return self.signer.loads(request.cookies[cookie], salt=salt, max_age=max_age, return_timestamp=True)
        except BadSignature:
            return None

    def session(self, request: Request) -> tuple[str, float] | None:
        signed = self.signed(request, SESSION_COOKIE, SESSION_SALT, SESSION_SECONDS)
        if signed is None:
            return None
        return signed[0], (datetime.now(UTC) - signed[1]).total_seconds()

    def keep(self, response: Response, discord_id: str) -> None:
        response.set_cookie(
            SESSION_COOKIE,
            self.signer.dumps(discord_id, salt=SESSION_SALT),
            max_age=SESSION_SECONDS,
            domain=self.cookie_domain,
            secure=True,
            httponly=True,
            samesite="lax",
        )

    def forget(self, response: Response) -> None:
        response.delete_cookie(SESSION_COOKIE, domain=self.cookie_domain, secure=True, httponly=True, samesite="lax")

    def start(self, response: Response, state: str, target: str) -> None:
        response.set_cookie(
            START_COOKIE,
            self.signer.dumps([state, target], salt=START_SALT),
            max_age=START_SECONDS,
            path=CALLBACK_PATH,
            secure=True,
            httponly=True,
            samesite="lax",
        )

    def started_target(self, request: Request) -> str | None:
        signed = self.signed(request, START_COOKIE, START_SALT, START_SECONDS)
        if signed is None or "state" not in request.query_params:
            return None
        state, target = signed[0]
        return target if compare_digest(state, request.query_params["state"]) else None

    def end_start(self, response: Response) -> None:
        response.delete_cookie(START_COOKIE, path=CALLBACK_PATH, secure=True, httponly=True, samesite="lax")

    def analytics_id(self, discord_id: str) -> str:
        return hmac.new(self.analytics_key, discord_id.encode(), hashlib.sha256).hexdigest()

    def same_site_origin(self, request: Request) -> bool:
        return "origin" in request.headers and request.headers["origin"] in self.origins

    def allowed_target(self, target: str) -> bool:
        return origin_of(target) in self.origins

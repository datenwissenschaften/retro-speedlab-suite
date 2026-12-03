from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode, urlsplit

from fastapi import Request, Response
from itsdangerous import BadSignature, URLSafeTimedSerializer

from .settings import SsoSettings

SESSION_COOKIE = "retro_speedlab_owner"
SESSION_SALT = "session"
SESSION_SECONDS = 30 * 24 * 60 * 60
TICKET_SALT = "ticket"
TICKET_SECONDS = 60
ADOPT_PATH = "/_gate/adopt"
SECURE_SCHEME = "https"


class Gate:
    def __init__(self, settings: SsoSettings) -> None:
        self.settings = settings
        self.signer = URLSafeTimedSerializer(settings.secret)

    def sign(self, value: Any, salt: str) -> str:
        return self.signer.dumps(value, salt=salt)

    def signed(self, token: str, salt: str, max_age: int) -> tuple[Any, datetime] | None:
        try:
            return self.signer.loads(token, salt=salt, max_age=max_age, return_timestamp=True)
        except BadSignature:
            return None

    def session_age(self, request: Request) -> float | None:
        if SESSION_COOKIE not in request.cookies:
            return None
        signed = self.signed(request.cookies[SESSION_COOKIE], SESSION_SALT, SESSION_SECONDS)
        if signed is None or signed[0] != self.settings.owner_id:
            return None
        return (datetime.now(UTC) - signed[1]).total_seconds()

    def shares_cookie(self, host: str) -> bool:
        domain = self.settings.cookie_domain
        return host == domain or host.endswith(f".{domain}")

    def keep_session(self, response: Response, host: str) -> None:
        shared = self.shares_cookie(host)
        response.set_cookie(
            SESSION_COOKIE,
            self.sign(self.settings.owner_id, SESSION_SALT),
            max_age=SESSION_SECONDS,
            domain=self.settings.cookie_domain if shared else None,
            secure=True,
            httponly=True,
            samesite="lax" if shared else "none",
        )

    def allowed(self, target: str) -> bool:
        parts = urlsplit(target)
        return (
            parts.scheme == SECURE_SCHEME
            and parts.hostname in self.settings.hosts
            and parts.port is None
            and parts.username is None
            and parts.password is None
        )

    def ticket_host(self, ticket: str) -> str | None:
        signed = self.signed(ticket, TICKET_SALT, TICKET_SECONDS)
        return None if signed is None else signed[0]

    def destination(self, target: str) -> str:
        host = urlsplit(target).hostname
        if host is None or self.shares_cookie(host):
            return target
        query = urlencode({"ticket": self.sign(host, TICKET_SALT), "rd": target})
        return f"{SECURE_SCHEME}://{host}{ADOPT_PATH}?{query}"

from dataclasses import dataclass
from urllib.parse import urlsplit

from ..highscores.settings import DiscordLogin


@dataclass(slots=True, frozen=True)
class SsoSettings:
    url: str
    secret: str
    owner_id: str
    hosts: frozenset[str]
    login: DiscordLogin

    @property
    def host(self) -> str:
        host = urlsplit(self.url).hostname
        if host is None:
            raise ValueError(f"SSO_URL names no host: {self.url}")
        return host

    @property
    def cookie_domain(self) -> str:
        return self.host.split(".", 1)[1]

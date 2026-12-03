from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class DiscordLogin:
    client_id: str
    client_secret: str

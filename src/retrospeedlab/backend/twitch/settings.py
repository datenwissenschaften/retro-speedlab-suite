from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class TwitchSettings:
    client_id: str
    client_secret: str

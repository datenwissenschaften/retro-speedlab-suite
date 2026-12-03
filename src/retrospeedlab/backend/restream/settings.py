from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class RestreamSettings:
    client_id: str
    client_secret: str
    refresh_token: str
    channel_ids: tuple[int, ...]

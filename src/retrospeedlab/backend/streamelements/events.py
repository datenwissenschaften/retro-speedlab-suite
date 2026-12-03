import httpx
from pydantic import BaseModel

from .session import session_data

REQUEST_TIMEOUT_SECONDS = 10.0


class StreamEvent(BaseModel):
    name: str
    amount: int


class StreamEvents(BaseModel):
    follower: str | None
    subscriber: str | None
    raid: StreamEvent | None
    cheer: StreamEvent | None
    followers: int
    subscribers: int


def _name(entry: dict) -> str | None:
    return entry["name"] or None


def _event(entry: dict) -> StreamEvent | None:
    return StreamEvent(name=entry["name"], amount=entry["amount"]) if entry["name"] else None


async def read_stream_events() -> StreamEvents:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        data = await session_data(client)
    return StreamEvents(
        follower=_name(data["follower-latest"]),
        subscriber=_name(data["subscriber-latest"]),
        raid=_event(data["raid-latest"]),
        cheer=_event(data["cheer-latest"]),
        followers=data["follower-total"]["count"],
        subscribers=data["subscriber-total"]["count"],
    )

import asyncio
from collections.abc import Awaitable, Callable

import httpx
from deltalake.exceptions import DeltaError
from loguru import logger
from sqlalchemy.exc import SQLAlchemyError

from ..lakehouse.lake import LakeUnavailable
from ..live.speedrun import Speedrun
from ..live.store import SNAPSHOT, LiveStore
from .events import event_kind
from .line import Refusal
from .moment import SPEEDRUN, Moment, last_shown, read_moment

POLL_SECONDS = 15
EXPECTED = (httpx.HTTPError, ValueError, KeyError, LookupError, SQLAlchemyError, DeltaError, OSError)

Observer = Callable[[Moment | None, Moment, str | None], Awaitable[None]]


def live_moment(store: LiveStore) -> Moment | None:
    if SNAPSHOT not in store.documents:
        return None
    metadata = store.metadata()
    if SPEEDRUN not in metadata:
        return None
    speedrun = Speedrun.model_validate(metadata[SPEEDRUN])
    return read_moment(speedrun, metadata)


def same_game(previous: Moment | None, current: Moment) -> Moment | None:
    return previous if previous is not None and previous.slug == current.slug else None


async def watch(store: LiveStore, observers: list[Observer]) -> None:
    previous: Moment | None = None
    while True:
        await asyncio.sleep(POLL_SECONDS)
        try:
            current = live_moment(store)
        except EXPECTED as error:
            logger.error(f"The live run cannot be read: {error!r}")
            continue
        if current is None:
            continue
        previous = same_game(previous, current)
        kind = event_kind(previous, current)
        for observe in observers:
            try:
                await observe(previous, current, kind)
            except LakeUnavailable:
                continue  # the lake reported its outage once, so this poll skips the observer quietly
            except EXPECTED as error:
                report = logger.warning if isinstance(error, Refusal) else logger.error
                report(f"The live narration failed: {error!r}")
        previous = last_shown(previous, current)

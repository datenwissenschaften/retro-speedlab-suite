import asyncio
import math
import re
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from ..database import engine
from ..games.collection import collection
from ..games.runs import stored_run
from ..live.router import live_game, store
from ..live.store import SNAPSHOT
from ..rotation.router import current_turns
from ..tech_stack.model import CollectionGame
from .board import PerkBoard, Pick
from .picked import lab_on_air
from .redemption import Redemption, Rejected, only_answer

PICKED_FOR = timedelta(minutes=10)
NOT_LETTER = re.compile(r"[^a-z0-9]")
MINUTE_SECONDS = 60


def plain(text: str) -> str:
    return NOT_LETTER.sub("", text.lower())


def chosen_game(wanted: str, choices: list[CollectionGame]) -> CollectionGame:
    if not choices:
        raise Rejected("no other game is searched right now.")
    found = [game for game in choices if plain(wanted) in (plain(game.slug), plain(game.title))]
    if not found:
        raise Rejected(f"pick one of the games searched right now: {', '.join(game.title for game in choices)}.")
    return found[0]


def searched_slugs(now: datetime) -> set[str]:
    return {slug for turn in current_turns(now) if not turn.best_runs for slug in turn.games}


def stored_version(game: CollectionGame) -> str:
    with Session(engine) as session:
        run = stored_run(session, game)
    if run is None:
        raise Rejected(f"{game.title} has no proven run to show yet.")
    return run.game.version


async def pick_game(board: PerkBoard, redemption: Redemption, now: datetime) -> str:
    wanted = only_answer(redemption)
    perks = board.shown(now)
    if perks.pick is not None:
        minutes = math.ceil((perks.pick.until - now).total_seconds() / MINUTE_SECONDS)
        raise Rejected(f"{perks.pick.title} is on stream for {minutes} more min by {perks.pick.viewer}'s pick.")
    if SNAPSHOT in store.documents and lab_on_air(store.metadata()):
        raise Rejected("the lab is on stream right now.")
    searched = searched_slugs(now) - {live_game()}
    game = chosen_game(wanted, [game for game in (await collection()).games if game.slug in searched])
    version = await asyncio.to_thread(stored_version, game)
    pick = Pick(game=game.slug, title=game.title, version=version, viewer=redemption.viewer, until=now + PICKED_FOR)
    board.keep(perks.model_copy(update={"pick": pick}))
    return f"{game.title} is on stream for the next 10 minutes. Its search keeps running as before."

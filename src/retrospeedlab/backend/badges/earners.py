from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..games.collection import board_line
from ..games.runs import stored_runs
from ..highscores.board import ai_record
from ..highscores.model import Highscore
from ..players.store import DETACHED
from ..tech_stack.model import CollectionGame
from .model import BeatAiBadge


@dataclass(frozen=True, slots=True)
class Earner:
    discord_id: str
    name: str
    game: CollectionGame
    frames: int
    ai_frames: int


def game_earners(session: Session, game: CollectionGame, ai_frames: int, badged: set[str]) -> list[Earner]:
    query = select(Highscore.discord_id, Highscore.name, Highscore.version, Highscore.frames).where(
        Highscore.game == game.slug, Highscore.frames < ai_frames
    )
    return [
        Earner(row.discord_id, row.name, game, row.frames, ai_frames)
        for row in session.execute(query.order_by(Highscore.set_at))
        if board_line(row.version) == board_line(game.version)
        and not row.discord_id.startswith(DETACHED)
        and row.discord_id not in badged
    ]


def earners(session: Session, games: list[CollectionGame]) -> list[Earner]:
    runs, badged = stored_runs(session, games), set(session.scalars(select(BeatAiBadge.discord_id)))
    found: dict[str, Earner] = {}
    for game in games:
        ai = ai_record(runs[game.slug] if game.slug in runs else None)
        for earner in [] if ai is None else game_earners(session, game, ai.frames, badged):
            found.setdefault(earner.discord_id, earner)
    return list(found.values())

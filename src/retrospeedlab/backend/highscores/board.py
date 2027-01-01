from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..games.collection import board_line
from ..live.speedrun import Speedrun
from ..tech_stack.model import CollectionGame
from .model import FRAME_RATE, Board, BoardEntry, Highscore, HumanPlays, LevelEntry

TOP_PLACES = 10
AI_NAME = "RetroSpeedLab AI"


@dataclass(frozen=True, slots=True)
class HumanScore:
    name: str
    frames: int
    set_at: datetime


@dataclass(frozen=True, slots=True)
class HumanLevel:
    name: str
    level: int
    frames: int
    set_at: datetime


def ai_record(speedrun: Speedrun | None) -> BoardEntry | None:
    if speedrun is None or not speedrun.won:
        return None
    return BoardEntry(place=0, name=AI_NAME, ai=True, frames=speedrun.frames, seconds=speedrun.seconds)


def ai_splits(speedrun: Speedrun | None) -> list[float]:
    if speedrun is None or not speedrun.won:
        return []
    levels = {level.name for level in speedrun.levels}
    return [split.seconds for split in speedrun.splits if split.level in levels]


def human(highscore: HumanScore) -> BoardEntry:
    seconds = highscore.frames / FRAME_RATE
    return BoardEntry(place=0, name=highscore.name, ai=False, frames=highscore.frames, seconds=seconds)


def ranked(entries: list[BoardEntry]) -> list[BoardEntry]:
    ordered = sorted(entries, key=lambda entry: (entry.frames, not entry.ai))
    placed = [entry.model_copy(update={"place": place}) for place, entry in enumerate(ordered, 1)]
    return [entry for entry in placed if entry.place <= TOP_PLACES or entry.ai]


def ranked_levels(levels: list[HumanLevel], wins: int) -> list[LevelEntry]:
    furthest = sorted(levels, key=lambda reached: (-reached.level, reached.frames, reached.set_at))[:TOP_PLACES]
    return [
        LevelEntry(
            place=wins + place,
            name=reached.name,
            level=reached.level,
            frames=reached.frames,
            seconds=reached.frames / FRAME_RATE,
        )
        for place, reached in enumerate(furthest, 1)
    ]


def game_board(
    game: CollectionGame,
    speedrun: Speedrun | None,
    scores: list[HumanScore],
    plays: HumanPlays | None,
    itch_plays: HumanPlays | None,
    levels: list[HumanLevel],
) -> Board:
    ai = ai_record(speedrun)
    fastest = sorted(scores, key=lambda score: (score.frames, score.set_at))[:TOP_PLACES]
    entries = [human(score) for score in fastest] + ([ai] if ai else [])
    return Board(
        game=game.slug,
        title=game.title,
        version=game.version,
        released=game.released,
        frame_rate=FRAME_RATE,
        humans=len(scores),
        entries=ranked(entries),
        levels=ranked_levels(levels, len(scores) + (ai is not None)),
        ai_splits=ai_splits(speedrun),
        plays=plays,
        itch_plays=itch_plays,
    )


def line_versions(session: Session, game: str, version: str) -> list[str]:
    versions = session.scalars(select(Highscore.version).where(Highscore.game == game).distinct())
    return [stored for stored in versions if board_line(stored) == board_line(version)]


def place_of(session: Session, highscore: Highscore, speedrun: Speedrun | None) -> int:
    ai = ai_record(speedrun)
    ahead = select(func.count()).where(
        Highscore.game == highscore.game,
        Highscore.version.in_(line_versions(session, highscore.game, highscore.version)),
        (Highscore.frames < highscore.frames)
        | ((Highscore.frames == highscore.frames) & (Highscore.set_at < highscore.set_at)),
    )
    return 1 + session.scalars(ahead).one() + (ai is not None and ai.frames <= highscore.frames)

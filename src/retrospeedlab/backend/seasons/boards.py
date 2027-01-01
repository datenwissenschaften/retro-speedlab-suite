from sqlalchemy import Row, select, union_all
from sqlalchemy.orm import Session

from ..database import as_utc
from ..games.collection import board_line
from ..games.runs import stored_runs
from ..highscores.board import HumanScore, game_board
from ..highscores.model import Board, Highscore
from ..tech_stack.model import CollectionGame
from .model import SeasonRun
from .periods import Period

VerifiedRow = Row[tuple[str, str, str, str, int]]


def verified_rows(session: Session, period: Period) -> list[VerifiedRow]:
    queries = [
        select(table.game, table.version, table.discord_id, table.name, table.frames, table.set_at).where(
            table.set_at >= period.starts, table.set_at < period.ends
        )
        for table in (SeasonRun, Highscore)
    ]
    return list(session.execute(union_all(*queries)))


def human_bests(rows: list[VerifiedRow], slug: str, version: str) -> list[HumanScore]:
    line = board_line(version)
    played = [row for row in rows if row.game == slug and board_line(row.version) == line]
    bests: dict[str, HumanScore] = {}
    for row in sorted(played, key=lambda row: (row.frames, as_utc(row.set_at))):
        bests.setdefault(row.discord_id, HumanScore(name=row.name, frames=row.frames, set_at=as_utc(row.set_at)))
    return list(bests.values())


def period_boards(session: Session, games: list[CollectionGame], period: Period) -> list[Board]:
    rows, runs = verified_rows(session, period), stored_runs(session, games)
    return [
        game_board(
            game,
            runs[game.slug] if game.slug in runs else None,
            human_bests(rows, game.slug, game.version),
            None,
            None,
            [],
        )
        for game in games
    ]

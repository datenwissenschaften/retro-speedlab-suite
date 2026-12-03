from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import as_utc
from ..highscores.board import TOP_PLACES, human, ranked
from ..highscores.model import Board
from ..tech_stack.model import CollectionGame
from .boards import human_bests, period_boards, verified_rows
from .model import ArchivedBoard, SeasonRun
from .periods import finished_season, month_of, named_season


def archived_seasons(session: Session) -> list[str]:
    return list(session.scalars(select(ArchivedBoard.season).distinct().order_by(ArchivedBoard.season.desc())))


def archived_boards(session: Session, season: str) -> list[Board]:
    boards = session.scalars(
        select(ArchivedBoard.board).where(ArchivedBoard.season == season).order_by(ArchivedBoard.id)
    )
    return [Board.model_validate(board) for board in boards]


def archive_finished_season(session: Session, games: list[CollectionGame], now: datetime) -> str | None:
    season = finished_season(now)
    if season is None or season.name in archived_seasons(session):
        return None
    boards = period_boards(session, games, season)
    session.add_all(
        ArchivedBoard(season=season.name, game=board.game, board=board.model_dump(mode="json")) for board in boards
    )
    session.commit()
    return season.name


def played_archives(session: Session, discord_id: str) -> list[ArchivedBoard]:
    played = session.execute(select(SeasonRun.game, SeasonRun.set_at).where(SeasonRun.discord_id == discord_id))
    boards = {(game, month_of(as_utc(set_at).date()).name) for game, set_at in played}
    archives = session.scalars(select(ArchivedBoard))
    return [archived for archived in archives if (archived.game, archived.season) in boards]


def rebuilt_archives(session: Session, archives: list[ArchivedBoard]) -> None:
    for archived in archives:
        board = Board.model_validate(archived.board)
        scores = human_bests(verified_rows(session, named_season(archived.season)), board.game, board.version)
        fastest = sorted(scores, key=lambda score: (score.frames, score.set_at))[:TOP_PLACES]
        entries = ranked([human(score) for score in fastest] + [entry for entry in board.entries if entry.ai])
        archived.board = board.model_copy(update={"entries": entries, "humans": len(scores)}).model_dump(mode="json")

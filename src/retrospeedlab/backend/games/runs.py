from datetime import datetime
from typing import Any

from sqlalchemy import JSON, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base
from ..lakehouse.outbox import runs
from ..live.knowledge import Learned, read_learned
from ..live.speedrun import Speedrun
from ..tech_stack.model import CollectionGame
from .collection import current_run


class GameRun(Base):
    __tablename__ = "game_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    game: Mapped[str] = mapped_column(String(200), unique=True)
    reported: Mapped[dict[str, Any]] = mapped_column(JSON)


def _game_run(session: Session, game: str) -> GameRun | None:
    return session.scalars(select(GameRun).where(GameRun.game == game)).one_or_none()


def remember_run(session: Session, topic: str, game: str, reported: dict[str, Any]) -> None:
    run = _game_run(session, game)
    if run is None:
        run = GameRun(game=game)
        session.add(run)
    run.reported = reported
    runs.publish(session, topic, game, reported)
    session.commit()


def reported_run(session: Session, game: str) -> dict[str, Any] | None:
    run = _game_run(session, game)
    return None if run is None else run.reported


def stored_run(session: Session, game: CollectionGame) -> Speedrun | None:
    run = _game_run(session, game.slug)
    return None if run is None else current_run(Speedrun.model_validate(run.reported), game)


def stored_knowledge(session: Session, game: CollectionGame) -> Learned | None:
    run = _game_run(session, game.slug)
    if run is None or current_run(Speedrun.model_validate(run.reported), game) is None:
        return None
    return read_learned(run.reported)


def stored_runs(session: Session, games: list[CollectionGame]) -> dict[str, Speedrun]:
    reported = {run.game: Speedrun.model_validate(run.reported) for run in session.scalars(select(GameRun))}
    runs = {game.slug: current_run(reported[game.slug], game) for game in games if game.slug in reported}
    return {slug: run for slug, run in runs.items() if run is not None}


def latest_report(session: Session, live: datetime) -> datetime:
    reported = [datetime.fromisoformat(run["updated_at"]) for run in session.scalars(select(GameRun.reported))]
    return max([live, *reported])

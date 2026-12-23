import asyncio
import base64
from datetime import timedelta

from loguru import logger
from sqlalchemy import delete, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import engine, utc_now
from ..games.collection import board_line
from ..highscores.board import line_versions
from ..highscores.model import Highscore
from ..players.model import Player
from ..share.facts import shared_highscore
from ..tech_stack.model import CollectionGame
from .model import Attempt, DeathSpot, GhostRun, PlayedAttempt

KEPT_FOR = timedelta(days=30)
DEATHS_SHOWN = 30
FORGET_EVERY_SECONDS = 6 * 60 * 60


def saved_attempt(session: Session, game: str, played: PlayedAttempt, player: Player | None) -> None:
    session.add(Attempt(game=game, player_id=None if player is None else player.id, **played.model_dump()))
    session.commit()


def shown_name(player: Player | None) -> str:
    return player.name if player is not None and player.show_name else ""


def recent_deaths(session: Session, game: str, version: str, level: int) -> list[DeathSpot]:
    query = (
        select(Attempt, Player)
        .outerjoin(Player, Player.id == Attempt.player_id)
        .where(
            Attempt.game == game,
            Attempt.version.startswith(f"{board_line(version)}."),
            Attempt.level == level,
            Attempt.died,
            Attempt.created >= utc_now() - KEPT_FOR,
        )
        .order_by(Attempt.id.desc())
        .limit(DEATHS_SHOWN)
    )
    rows = session.execute(query).all()
    return [DeathSpot(area=attempt.area, x=attempt.x, y=attempt.y, name=shown_name(player)) for attempt, player in rows]


def fastest_human(session: Session, game: str, version: str) -> GhostRun | None:
    query = (
        select(Highscore)
        .where(Highscore.game == game, Highscore.version.in_(line_versions(session, game, version)))
        .order_by(Highscore.frames, Highscore.set_at)
        .limit(1)
    )
    best = session.scalars(query).one_or_none()
    return None if best is None else ghost_of(best)


def challenger(session: Session, game: CollectionGame, run: str) -> GhostRun | None:
    shared = shared_highscore(session, game, run)
    # a run of another board line plays other levels, so its ghost would wander off
    if shared is None or board_line(shared.version) != board_line(game.version):
        return None
    return ghost_of(shared)


def ghost_of(highscore: Highscore) -> GhostRun:
    return GhostRun(name=highscore.name, frames=highscore.frames, inputs=base64.b64encode(highscore.inputs).decode())


def unlinked_attempts(session: Session, player: Player) -> None:
    session.execute(update(Attempt).where(Attempt.player_id == player.id).values(player_id=None))


def forget_old_attempts() -> None:
    with Session(engine) as session:
        forgotten = session.execute(delete(Attempt).where(Attempt.created < utc_now() - KEPT_FOR)).rowcount
        session.commit()
    logger.info(f"Ghosts: {forgotten} attempts older than {KEPT_FOR.days} days were deleted")


async def forget_regularly() -> None:
    while True:
        try:
            await asyncio.to_thread(forget_old_attempts)
        except SQLAlchemyError as error:
            logger.error(f"Ghosts: old attempts could not be deleted: {error!r}")
        await asyncio.sleep(FORGET_EVERY_SECONDS)

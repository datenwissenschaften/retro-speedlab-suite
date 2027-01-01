from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import utc_now
from ..games.collection import board_line
from ..lakehouse.outbox import HIGHSCORES, LEVEL_RUNS, publish
from ..lakehouse.payloads import highscore_payload, level_run_payload
from ..seasons.model import SeasonRun
from .board import line_versions
from .model import Highscore, LevelRun, ReachedRun, VerifiedRun


def best_of(session: Session, run: VerifiedRun, discord_id: str) -> Highscore | None:
    query = select(Highscore).where(
        Highscore.game == run.game,
        Highscore.version.in_(line_versions(session, run.game, run.version)),
        Highscore.discord_id == discord_id,
    )
    return session.scalars(query).one_or_none()


# a second save that raced the player's first one finds the row the first one stored and updates it
def kept_best(session: Session, run: VerifiedRun, discord_id: str, name: str) -> tuple[Highscore, bool]:
    try:
        return kept(session, run, discord_id, name)
    except IntegrityError:
        session.rollback()
        return kept(session, run, discord_id, name)


def kept(session: Session, run: VerifiedRun, discord_id: str, name: str) -> tuple[Highscore, bool]:
    highscore = best_of(session, run, discord_id)
    if highscore is None:
        highscore = Highscore(game=run.game, version=run.version, discord_id=discord_id, frames=run.frames + 1)
        session.add(highscore)
    improved = run.frames < highscore.frames
    highscore.name = name
    played_at = utc_now()
    if improved:
        highscore.version, highscore.frames, highscore.inputs = run.version, run.frames, run.inputs
        highscore.set_at = played_at
    session.add(
        SeasonRun(
            game=run.game,
            version=run.version,
            discord_id=discord_id,
            name=name,
            frames=run.frames,
            set_at=played_at,
        )
    )
    session.flush()
    publish(session, HIGHSCORES, str(highscore.id), highscore_payload(highscore))
    session.commit()
    return highscore, improved


def furthest_of(session: Session, run: ReachedRun, discord_id: str) -> LevelRun | None:
    reached = session.scalars(select(LevelRun).where(LevelRun.game == run.game, LevelRun.discord_id == discord_id))
    return next((stored for stored in reached if board_line(stored.version) == board_line(run.version)), None)


def kept_furthest(session: Session, run: ReachedRun, discord_id: str, name: str) -> tuple[LevelRun, bool]:
    try:
        return kept_level(session, run, discord_id, name)
    except IntegrityError:
        session.rollback()
        return kept_level(session, run, discord_id, name)


def kept_level(session: Session, run: ReachedRun, discord_id: str, name: str) -> tuple[LevelRun, bool]:
    reached = furthest_of(session, run, discord_id)
    if reached is None:
        reached = LevelRun(game=run.game, version=run.version, discord_id=discord_id, level=run.level - 1)
        session.add(reached)
    improved = run.level > reached.level
    reached.name = name
    if improved:
        reached.version, reached.level, reached.frames, reached.inputs = run.version, run.level, run.frames, run.inputs
        reached.set_at = utc_now()
    session.flush()
    publish(session, LEVEL_RUNS, str(reached.id), level_run_payload(reached))
    session.commit()
    return reached, improved

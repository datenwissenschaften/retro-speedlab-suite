from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import utc_now
from ..lakehouse.outbox import HIGHSCORES, publish
from ..lakehouse.payloads import highscore_payload
from ..seasons.model import SeasonRun
from .board import line_versions
from .model import Highscore, VerifiedRun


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

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from retrospeedlab import topics

from ..lakehouse.outbox import publish
from ..players.model import Player
from .model import CATEGORIES, GameRating, Rating, VersionRatings

GAME_RATINGS = topics.GAME_RATINGS
MEAN_DIGITS = 2


def kept(session: Session, game: str, rating: Rating, player: Player | None) -> None:
    found = select(GameRating).where(
        GameRating.game == game, GameRating.version == rating.version, GameRating.visit == rating.visit
    )
    row = session.scalars(found).one_or_none()
    if row is None:
        row = GameRating(game=game)
        session.add(row)
    fields = rating.model_dump()
    for field, value in fields.items():
        setattr(row, field, value)
    row.player_id = None if player is None else player.id
    publish(session, GAME_RATINGS, f"{game}/{rating.version}/{rating.visit}", {"game": game, **fields})
    session.commit()


# a second rating that raced the visit's first one finds the row the first one stored and replaces it
def rated(session: Session, game: str, rating: Rating, player: Player | None) -> None:
    try:
        kept(session, game, rating, player)
    except IntegrityError:
        session.rollback()
        kept(session, game, rating, player)


def summary(session: Session, game: str) -> list[VersionRatings]:
    scores = (GameRating.gameplay, GameRating.graphics, GameRating.sound, GameRating.controls, GameRating.fun)
    query = (
        select(GameRating.version, func.count(GameRating.id), *map(func.avg, scores))
        .where(GameRating.game == game)
        .group_by(GameRating.version)
        .order_by(func.min(GameRating.id))
    )
    return [
        VersionRatings(
            version=version,
            ratings=count,
            means={category: round(float(mean), MEAN_DIGITS) for category, mean in zip(CATEGORIES, found, strict=True)},
        )
        for version, count, *found in session.execute(query).all()
    ]


def unlinked_ratings(session: Session, player: Player) -> None:
    session.execute(update(GameRating).where(GameRating.player_id == player.id).values(player_id=None))

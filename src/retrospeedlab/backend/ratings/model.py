from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base

LOWEST, HIGHEST = 1, 5
VISIT_LENGTH = 64
TAKE_LENGTH = 64
CATEGORIES = ("gameplay", "graphics", "sound", "controls", "fun")
Score = Annotated[int, Field(strict=True, ge=LOWEST, le=HIGHEST)]


class GameRating(Base):
    __tablename__ = "game_ratings"
    __table_args__ = (UniqueConstraint("game", "version", "visit"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game: Mapped[str] = mapped_column(String(200))
    version: Mapped[str] = mapped_column(String(32))
    visit: Mapped[str] = mapped_column(String(VISIT_LENGTH))
    gameplay: Mapped[int]
    graphics: Mapped[int]
    sound: Mapped[int]
    controls: Mapped[int]
    fun: Mapped[int]
    take: Mapped[str | None] = mapped_column(String(TAKE_LENGTH))
    player_id: Mapped[int | None] = mapped_column(index=True)


class Rating(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: str = Field(max_length=32)
    visit: str = Field(min_length=1, max_length=VISIT_LENGTH)
    gameplay: Score
    graphics: Score
    sound: Score
    controls: Score
    fun: Score
    take: str | None = Field(min_length=1, max_length=TAKE_LENGTH)


class VersionRatings(BaseModel):
    version: str
    ratings: int
    means: dict[str, float]

from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from ..highscores.model import NAME_LENGTH

DISCORD_ID_LENGTH = 32
AVATAR_LENGTH = 64
ANONYMOUS = "Anonymous"
AVATAR_URL = "https://cdn.discordapp.com/avatars/{discord_id}/{avatar}.png?size=64"


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    discord_id: Mapped[str] = mapped_column(String(DISCORD_ID_LENGTH), unique=True)
    name: Mapped[str] = mapped_column(String(NAME_LENGTH))
    avatar: Mapped[str | None] = mapped_column(String(AVATAR_LENGTH))
    show_name: Mapped[bool]
    analytics: Mapped[bool]
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    @property
    def board_name(self) -> str:
        return self.name if self.show_name else ANONYMOUS

    @property
    def avatar_url(self) -> str | None:
        return None if self.avatar is None else AVATAR_URL.format(discord_id=self.discord_id, avatar=self.avatar)


class PlayerChoices(BaseModel):
    show_name: bool
    analytics: bool


class PersonalBest(BaseModel):
    game: str
    title: str
    version: str
    frames: int
    seconds: float
    place: int
    run: str


class PlayerProfile(BaseModel):
    id: int
    name: str
    board_name: str
    avatar_url: str | None
    show_name: bool
    analytics: bool
    analytics_id: str | None
    since: datetime
    bests: list[PersonalBest]
    theme_to_pick: str | None

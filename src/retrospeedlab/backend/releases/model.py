from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from ..discord.post import Announcement
from ..games.collection import keeps_board
from .changelog import headline

KEPT_BOARD = "Your times still count."
FRESH_BOARD = "The board starts fresh."


class AnnouncedRelease(Base):
    __tablename__ = "announced_releases"
    __table_args__ = (UniqueConstraint("slug", "version"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(200))
    version: Mapped[str] = mapped_column(String(32))


class Release(BaseModel):
    slug: str
    title: str
    version: str
    pitch: str
    notes: list[str]
    new_game: bool
    at: datetime


def release_announcement(channel: str, release: Release, link: str) -> Announcement:
    if release.new_game:
        text = f"{release.pitch}\nPlay it in the browser and race the AI: {link}"
        return Announcement(channel, None, f"🎮 New game: {release.title} {release.version}", text, link)
    board = KEPT_BOARD if keeps_board(release.version) else FRESH_BOARD
    text = f"{headline(release.notes)} {board}\nPlay: {link}"
    return Announcement(channel, None, f"🆕 {release.title} {release.version}", text, link)

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from ..players.model import DISCORD_ID_LENGTH


class BeatAiBadge(Base):
    __tablename__ = "beat_ai_badges"

    id: Mapped[int] = mapped_column(primary_key=True)
    discord_id: Mapped[str] = mapped_column(String(DISCORD_ID_LENGTH), unique=True)
    game: Mapped[str] = mapped_column(String(200))
    frames: Mapped[int]

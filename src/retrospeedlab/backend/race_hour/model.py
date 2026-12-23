from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from ..highscores.model import Board
from ..seasons.model import Winner

DAY_LENGTH = 10


class AnnouncedRace(Base):
    __tablename__ = "announced_races"

    id: Mapped[int] = mapped_column(primary_key=True)
    day: Mapped[str] = mapped_column(String(DAY_LENGTH), unique=True)


class RaceHour(BaseModel):
    day: str
    starts: datetime
    ends: datetime
    live: bool
    board: Board
    previous: Winner | None

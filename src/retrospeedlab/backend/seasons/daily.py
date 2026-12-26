from datetime import datetime

from sqlalchemy.orm import Session

from ..tech_stack.model import CollectionGame
from .boards import period_boards
from .model import Daily
from .periods import daily_number, day_of
from .picks import daily_game


def daily_challenge(session: Session, games: list[CollectionGame], now: datetime) -> Daily:
    day = now.date()
    period = day_of(day)
    board = period_boards(session, [daily_game(games, day)], period)[0]
    return Daily(number=daily_number(day), day=day, ends=period.ends, board=board)

from datetime import date, datetime

from sqlalchemy.orm import Session

from ..tech_stack.model import CollectionGame
from .boards import period_boards
from .challenge import challenge_game
from .model import Daily
from .periods import daily_number, day_of, week_of


def daily_game(games: list[CollectionGame], day: date) -> CollectionGame:
    weekly = challenge_game(games, week_of(day))
    others = [game for game in sorted(games, key=lambda game: game.number) if game.slug != weekly.slug]
    # leaving out the week's game shifts the cycle by one place at most, so with four games or more no day repeats
    return others[daily_number(day) % len(others)]


def daily_challenge(session: Session, games: list[CollectionGame], now: datetime) -> Daily:
    day = now.date()
    period = day_of(day)
    board = period_boards(session, [daily_game(games, day)], period)[0]
    return Daily(number=daily_number(day), day=day, ends=period.ends, board=board)

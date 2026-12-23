from datetime import date, datetime

from sqlalchemy.orm import Session

from ..highscores.model import Board
from ..seasons.boards import period_boards
from ..seasons.challenge import winner
from ..seasons.model import Winner
from ..tech_stack.model import CollectionGame
from .model import RaceHour
from .schedule import last_race_day, next_race_day, race_game, race_on


def race_board(session: Session, games: list[CollectionGame], day: date) -> Board:
    return period_boards(session, [race_game(games, day)], race_on(day))[0]


def race_winner(session: Session, games: list[CollectionGame], day: date | None) -> Winner | None:
    return None if day is None else winner(race_board(session, games, day), race_on(day))


def race_hour(session: Session, games: list[CollectionGame], now: datetime) -> RaceHour:
    day = next_race_day(now)
    race = race_on(day)
    return RaceHour(
        day=race.name,
        starts=race.starts,
        ends=race.ends,
        live=race.starts <= now,
        board=race_board(session, games, day),
        previous=race_winner(session, games, last_race_day(now)),
    )

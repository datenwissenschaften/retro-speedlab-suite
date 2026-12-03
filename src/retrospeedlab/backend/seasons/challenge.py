from datetime import datetime

from sqlalchemy.orm import Session

from ..highscores.model import Board
from ..tech_stack.model import CollectionGame
from .boards import period_boards
from .model import Challenge, Winner
from .periods import WEEK, Period, challenge_number, week_of


def challenge_game(games: list[CollectionGame], week: Period) -> CollectionGame:
    ordered = sorted(games, key=lambda game: game.number)
    return ordered[challenge_number(week) % len(ordered)]


def week_board(session: Session, games: list[CollectionGame], week: Period) -> Board:
    return period_boards(session, [challenge_game(games, week)], week)[0]


def winner(board: Board, week: Period) -> Winner | None:
    humans = [entry for entry in board.entries if not entry.ai]
    if not humans:
        return None
    ai = [entry.seconds for entry in board.entries if entry.ai]
    return Winner(
        week=week.name,
        game=board.game,
        title=board.title,
        name=humans[0].name,
        seconds=humans[0].seconds,
        ai_seconds=ai[0] if ai else None,
    )


def weekly_challenge(session: Session, games: list[CollectionGame], now: datetime) -> Challenge:
    week = week_of(now.date())
    previous = week_of((week.starts - WEEK).date())
    # shortcut: last week's winner is recomputed on the game's current minor version, store it if a bump hides a run
    last_winner = winner(week_board(session, games, previous), previous) if challenge_number(previous) >= 0 else None
    return Challenge(
        week=week.name, starts=week.starts, ends=week.ends, board=week_board(session, games, week), previous=last_winner
    )

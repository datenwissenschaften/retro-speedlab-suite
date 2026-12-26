from datetime import date
from typing import Protocol

from .periods import Period, challenge_number, daily_number, week_of


# The backend and the ask app pick from their own collection models, so this module needs no database.
class Numbered(Protocol):
    @property
    def number(self) -> int: ...

    @property
    def slug(self) -> str: ...


def challenge_game[G: Numbered](games: list[G], week: Period) -> G:
    ordered = sorted(games, key=lambda game: game.number)
    return ordered[challenge_number(week) % len(ordered)]


def daily_game[G: Numbered](games: list[G], day: date) -> G:
    weekly = challenge_game(games, week_of(day))
    others = [game for game in sorted(games, key=lambda game: game.number) if game.slug != weekly.slug]
    # leaving out the week's game shifts the cycle by one place at most, so with four games or more no day repeats
    return others[daily_number(day) % len(others)]

from datetime import datetime

from ..games.router import SEARCHING_WITHIN
from ..highscores.model import Board, BoardEntry
from ..live.speedrun import Speedrun
from ..narration.facts import clock
from ..perks.game_pick import plain
from ..recap.sections import run_change
from ..tech_stack.model import CollectionGame
from .lines import words

SHOWN_PLACES = 5
MINUTE_SECONDS = 60
HOUR_SECONDS = 3600
DAY_SECONDS = 86400
COMMANDS = (
    "Commands: !now · !record <game> · !vs <game> · !leaderboard · !predict (mods) · !idea <text> · !how · !stats · "
    "!lab · !what · !team · !github · !discord. Channel points: Ask the AI (it answers in chat) · Emote rain (emotes "
    "fall on stream) · Name a worker (a search worker wears your name for an hour) · Pick the game on stream (type a "
    "game searched now, shown 10 min, the search never changes)."
)


def named_game(wanted: str, games: list[CollectionGame]) -> CollectionGame | None:
    return next((game for game in games if plain(wanted) in (plain(game.slug), plain(game.title))), None)


def unknown_game_line(wanted: str, link: str) -> str:
    return f"No RetroSpeedLab24 game is called {wanted[:40]!r}. All 24 games: {link}"


def ago(moment: datetime, now: datetime) -> str:
    seconds = (now - moment).total_seconds()
    if seconds < HOUR_SECONDS:
        return f"{max(1, round(seconds / MINUTE_SECONDS))} min ago"
    if seconds < 2 * DAY_SECONDS:
        return f"{round(seconds / HOUR_SECONDS)} h ago"
    return f"{round(seconds / DAY_SECONDS)} days ago"


def searched_level(run: Speedrun) -> str:
    return next((level.name for level in run.levels if run.searching in level.states), words(run.searching))


def cleared_levels(run: Speedrun) -> int:
    names = {level.name for level in run.levels}
    return sum(split.level in names for split in run.splits)


def now_line(run: Speedrun, now: datetime, link: str) -> str:
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    change = run_change(run.history, midnight)
    saved = 0 if change is None or change > 0 else round(-change * run.frame_rate)
    level, state = searched_level(run), words(run.searching)
    place = level if level == state else f"{level} ({state})"
    if now - run.updated_at > SEARCHING_WITHIN:
        return f"{run.game.title}: the search is paused, last on {place} {ago(run.updated_at, now)}. {link}"
    return f"{run.game.title}: the search is on {place}. {saved} frames saved today. {link}"


def record_line(game: CollectionGame, run: Speedrun | None, now: datetime, link: str) -> str:
    if run is None:
        return f"The AI has no proven run on {game.title} yet. {link}"
    if run.won:
        record = f"{game.title} record: {clock(run.seconds)} from power-on"
    else:
        record = f"{game.title}: no finish yet, the proven run clears {cleared_levels(run)} of {len(run.levels)} levels"
    improved = f", last improved {ago(run.history[-1].at, now)}" if run.history else ""
    return f"{record}{improved}. {link}"


def entry_line(entry: BoardEntry) -> str:
    return f"{entry.place}. {'the AI' if entry.ai else entry.name} {clock(entry.seconds)}"


def lead(human: BoardEntry, ai: BoardEntry) -> str:
    return human.name if human.frames < ai.frames else "the AI"


def vs_line(board: Board, play: str) -> str:
    humans = [entry for entry in board.entries if not entry.ai]
    ai = [entry for entry in board.entries if entry.ai]
    if not humans:
        rival = f"the AI {clock(ai[0].seconds)}" if ai else "the AI has not finished it either"
        return f"{board.title}: no human has finished it yet, {rival}. Be the first: {play}"
    best = humans[0]
    if not ai:
        return f"{board.title}: {best.name} {clock(best.seconds)}, the AI has no finish yet. Play it: {play}"
    gap = abs(best.seconds - ai[0].seconds)
    leader = "they are tied" if best.frames == ai[0].frames else f"{lead(best, ai[0])} leads by {gap:.2f} s"
    return (
        f"{board.title}: best human {best.name} {clock(best.seconds)} vs the AI {clock(ai[0].seconds)}, "
        f"{leader}. Play it: {play}"
    )


def leaderboard_line(board: Board, link: str) -> str:
    if not board.entries:
        return f"{board.title}: nobody has finished it yet. {link}"
    places = " · ".join(entry_line(entry) for entry in board.entries[:SHOWN_PLACES])
    return f"{board.title} top: {places} · {link}"

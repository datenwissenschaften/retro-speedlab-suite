import re
from pathlib import Path

from ..games.videos import LEVELS_DIRECTORY, shelf_directory
from ..lakehouse.lake import Row
from ..live.speedrun import Speedrun
from ..narration.events import WON as WON_KIND
from ..narration.facts import clock
from ..narration.moment import Moment, level_records
from ..tech_stack.model import GameListing
from .event import LAB, NEW_GAME, RECORD, SPOTLIGHT, WEEKLY, WON, Footage, PromotionEvent

SECONDS_PER_MINUTE = 60.0
RUN_VIDEO = "run.mp4"
VERIFIED = "Verified: the run replays frame-exact from power-on, found live on Twitch by the speedrun AI's search"
ORIGINAL = "one of the 24 original 8-bit RetroSpeedLab24 games, designed by a separate AI game designer"
GAME_FACT = re.compile(rf"Game: (.+), {re.escape(ORIGINAL)}")
SAVED_FACT = re.compile(r"Time saved: ([0-9.]+) s \(about")
CLEARED_FACT = re.compile(r"Levels cleared: (?:all|[0-9]+ of) ([0-9]+)")


def seconds(value: float) -> str:
    return f"{value:.2f} s"


def duration(value: float) -> str:
    return clock(value) if value >= SECONDS_PER_MINUTE else seconds(value)


def rounded(value: float) -> str:
    return f"{value:.2f} s (about {value:.1f} s)"


def cleared(finished: int, total: int) -> str:
    return f"Levels cleared: all {total}" if finished == total else f"Levels cleared: {finished} of {total}"


def level_event(current: Moment, before: dict[str, float], level: str, games: Path, link: str) -> PromotionEvent:
    now = current.level_seconds[level]
    number = current.levels.index(level) + 1
    facts = [f"Game: {current.game}, {ORIGINAL}", f"Level: {level}", f"New level time: {duration(now)}"]
    if level in before:
        facts += [f"Previous level time: {duration(before[level])}", f"Time saved: {rounded(before[level] - now)}"]
    else:
        facts.append("This is the first time the speedrun AI cleared this level")
    facts += [cleared(current.finished_levels, len(current.levels)), VERIFIED]
    final = number == len(current.levels)
    saved = before[level] - now if level in before else None
    shelf = shelf_directory(games, current.slug, current.version)
    footage = Footage(shelf / LEVELS_DIRECTORY / f"{number}.mp4", now, 0.0, final, current.game, saved)
    return PromotionEvent(f"{RECORD}:{current.slug}:{number}:{now:.3f}", RECORD, current.slug, facts, link, footage)


def fact(pattern: re.Pattern[str], facts: list[str]) -> str | None:
    found = [match.group(1) for match in map(pattern.match, facts) if match is not None]
    return found[0] if found else None


def record_footage(games: Path, version: str, key: str, facts: list[str]) -> Footage:
    _, slug, number, record = key.split(":")
    title, levels, saved = fact(GAME_FACT, facts), fact(CLEARED_FACT, facts), fact(SAVED_FACT, facts)
    if title is None or levels is None:
        raise ValueError(f"The facts of {key} name no game or level count")
    video = shelf_directory(games, slug, version) / LEVELS_DIRECTORY / f"{number}.mp4"
    return Footage(video, float(record), 0.0, number == levels, title, None if saved is None else float(saved))


def won_event(current: Moment, games: Path, link: str) -> PromotionEvent:
    last = current.levels[-1]
    facts = [
        f"Game: {current.game}, {ORIGINAL}",
        f"The speedrun AI beat the whole game for the first time: all {len(current.levels)} levels",
        f"Full run from power-on: {clock(current.seconds)} ({seconds(current.seconds)})",
        f"Final level: {last} in {duration(current.level_seconds[last])}",
        VERIFIED,
    ]
    level_start = current.seconds - current.level_seconds[last]
    shelf = shelf_directory(games, current.slug, current.version)
    footage = Footage(shelf / RUN_VIDEO, current.seconds, level_start, True, current.game, None)
    return PromotionEvent(f"{WON}:{current.slug}", WON, current.slug, facts, link, footage)


def spotlight_event(run: Speedrun, number: int, games: Path, link: str) -> PromotionEvent:
    level = run.levels[number - 1].name
    best = next(split.level_seconds for split in run.splits if split.level == level)
    facts = [
        f"Game: {run.game.title}, {ORIGINAL}",
        f"Level: {level}",
        f"The speedrun AI's fastest verified clear of this level so far: {duration(best)}",
        VERIFIED,
    ]
    video = shelf_directory(games, run.game.id, run.game.version) / LEVELS_DIRECTORY / f"{number}.mp4"
    footage = Footage(video, best, 0.0, number == len(run.levels), run.game.title, None)
    return PromotionEvent(
        f"{SPOTLIGHT}:{run.game.id}:{number}:{best:.3f}", SPOTLIGHT, run.game.id, facts, link, footage
    )


def moment_events(
    previous: Moment | None, current: Moment, kind: str | None, games: Path, link: str
) -> list[PromotionEvent]:
    if kind == WON_KIND:
        return [won_event(current, games, link)]
    if previous is None or previous.slug != current.slug:
        return []
    return [
        level_event(current, previous.level_seconds, level, games, link) for level in level_records(previous, current)
    ]


def lab_event(game: str, title: str, stamp: str, hours: float, moved: float, link: str) -> PromotionEvent:
    facts = [
        f"Game: {title}, {ORIGINAL}",
        "Claude Code changed the game's speedrun search in a lab run, and the change passed every check",
        f"The search moved on {hours:.1f} h later",
    ]
    if moved > 0:
        facts.append(f"It then reached {seconds(moved)} further into the game")
    if moved < 0:
        facts.append(f"It then ran {seconds(-moved)} faster")
    return PromotionEvent(f"{LAB}:{game}:{stamp}", LAB, game, facts, link, None)


def new_game_event(game: GameListing, link: str) -> PromotionEvent:
    facts = [
        f"New game: {game.title}, {ORIGINAL}",
        f"Genre: {game.genre}",
        f"Pitch: {game.pitch}",
        f"Play it in the browser and race the AI: {link}",
    ]
    return PromotionEvent(f"{NEW_GAME}:{game.slug}", NEW_GAME, game.slug, facts, link, None)


def weekly_event(week: str, summaries: list[Row], plays: list[Row], link: str) -> PromotionEvent:
    beaten = [row for row in summaries if row["won"]]
    facts = [
        f"RetroSpeedLab24 games the speedrun AI has beaten in verified runs: {len(beaten)} of {len(summaries)}",
        f"Lab runs by Claude Code so far: {sum(row['lab_runs'] for row in summaries)}, "
        f"changes shipped: {sum(row['lab_deployed'] for row in summaries)}",
    ]
    cuts = [row for row in summaries if row["saved_since_first_clear_seconds"]]
    if cuts:
        best = max(cuts, key=lambda row: row["saved_since_first_clear_seconds"])
        facts.append(
            f"Biggest cut since the first clear: {best['title']}, {seconds(best['saved_since_first_clear_seconds'])}"
        )
    week_plays = [row for row in plays if row["window"] == "last_week"]
    if week_plays:
        facts.append(f"Human players started {sum(row['started'] for row in week_plays)} games in the last 7 days")
    return PromotionEvent(f"{WEEKLY}:{week}", WEEKLY, None, facts, link, None)

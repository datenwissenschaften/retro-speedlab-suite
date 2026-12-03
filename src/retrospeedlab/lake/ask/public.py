from dataclasses import dataclass

from retrospeedlab.lake.lake.catalog import GAME_SUMMARY, GAMES, HIGHSCORES, RECORDS_DAILY, Table
from retrospeedlab.lake.sources.catalog import SOURCE_NUMBERS

STREAM_SOURCES = ("twitch", "youtube")


@dataclass(frozen=True, slots=True)
class PublicColumn:
    name: str
    description: str
    source: str


@dataclass(frozen=True, slots=True)
class PublicTable:
    name: str
    source: Table
    description: str
    columns: tuple[PublicColumn, ...]
    where: str | None


def kept(name: str, description: str) -> PublicColumn:
    return PublicColumn(name, description, name)


GAME = kept("game", "The game's slug; joins games.slug.")

PUBLIC_TABLES = (
    PublicTable(
        "games",
        GAMES,
        "RetroSpeedLab24's original 8-bit games, one row per game.",
        (
            kept("number", "Position in the collection, 1 to 24."),
            kept("slug", "Short id of the game, used by every other table."),
            kept("title", "The game's title."),
            kept("version", "Current version; boards are kept per major version."),
            kept("genre", "The game's genre."),
            kept("pitch", "One-sentence pitch."),
        ),
        None,
    ),
    PublicTable(
        "runs",
        GAME_SUMMARY,
        "The AI's current speedrun of each game, one row per game, refreshed every hour.",
        (
            GAME,
            kept("won", "True when the run reaches the credits."),
            kept("run_seconds", "Length of the current run in seconds; lower is better."),
            kept("record_seconds", "The AI's record in seconds; NULL until the run is won."),
            kept("frames", "Length of the current run in frames at 60 frames per second."),
            kept("levels", "Levels in the game."),
            kept("levels_cleared", "Levels the run clears."),
            kept("costliest_level", "The level that takes the run the longest."),
            kept("costliest_share", "Share of the run spent in the costliest level, 0 to 1."),
            kept("hours_searched", "Hours the speedrun AI has searched this game."),
            kept("lab_runs", "Lab sessions in which an AI agent studied the game."),
            kept("lab_deployed", "Lab sessions whose change was deployed."),
            kept(
                "saved_since_yesterday_seconds", "Seconds the record improved in the last day; NULL without a record."
            ),
            kept("run_updated_at", "When the run last changed (UTC)."),
        ),
        None,
    ),
    PublicTable(
        "records",
        RECORDS_DAILY,
        "The AI's record per game and day: how the speedruns improved over time.",
        (
            GAME,
            kept("date", "The day (UTC)."),
            kept("best_seconds", "Fastest won run of that day in seconds."),
            kept("record_seconds", "The record at the end of that day in seconds; lower is better."),
            kept("saved_seconds", "Seconds the record improved on that day."),
        ),
        None,
    ),
    PublicTable(
        "highscores",
        HIGHSCORES,
        "Times of human players on the boards of the website, without who set them.",
        (
            GAME,
            kept("version", "Game version the time was set on; times compare within one major version."),
            kept("frames", "The player's time in frames at 60 frames per second; lower is better."),
            kept("set_at", "When the time was set (UTC)."),
        ),
        None,
    ),
    PublicTable(
        "streams",
        SOURCE_NUMBERS,
        "Latest audience numbers of RetroSpeedLab's Twitch stream and YouTube channel.",
        (
            kept("source", "'twitch' or 'youtube'."),
            kept("metric", "What is counted, e.g. followers, video_views, viewers."),
            kept("label", "The metric's name for people."),
            kept("value", "The number."),
            kept("unit", "Unit of the value; empty for counts."),
            PublicColumn("time_window", "The period the number covers, e.g. 'all time'.", "window"),
            kept("measured_at", "When the number was read (UTC)."),
        ),
        f"source IN ({', '.join(repr(source) for source in STREAM_SOURCES)})",
    ),
)

from ..games.collection import board_line
from ..highscores.board import HumanLevel, HumanScore
from ..highscores.model import HumanPlays, PlayCounts
from ..live.speedrun import Speedrun
from ..reports.model import ReportResponse
from ..tech_stack.model import CollectionGame, GameListing
from .lake import GAME_RUNS, GAMES, HIGHSCORES, LEVEL_RUNS, LIVE_RUN, REPORTS, LakeTable, Row, rows

GAME_FIELDS = ("number", "slug", "title", "version", "genre", "pitch")
REPORT_FIELDS = ("id", "game", "name", "headline", "lines", "created", "updated")
PLAY_WINDOWS = ("last_day", "last_week", "all_time")


def live_speedrun() -> Speedrun | None:
    found = rows(LIVE_RUN)
    return None if not found else Speedrun.model_validate_json(found[0]["payload"])


def game_reports(game: str) -> list[ReportResponse]:
    found = [row for row in rows(REPORTS) if row["game"] == game]
    reports = [ReportResponse(**{field: row[field] for field in REPORT_FIELDS}) for row in found]
    return sorted(reports, key=lambda report: report.name, reverse=True)


def collection() -> list[GameListing]:
    games = [GameListing(**{field: row[field] for field in GAME_FIELDS}) for row in rows(GAMES)]
    return sorted(games, key=lambda game: game.number)


def game_runs() -> dict[str, Speedrun]:
    return {row["game"]: Speedrun.model_validate_json(row["payload"]) for row in rows(GAME_RUNS)}


def human_scores(game: CollectionGame) -> list[HumanScore]:
    return [
        HumanScore(name=row["name"], frames=row["frames"], set_at=row["set_at"])
        for row in rows(HIGHSCORES)
        if row["game"] == game.slug and board_line(row["version"]) == board_line(game.version)
    ]


def human_levels(game: CollectionGame) -> list[HumanLevel]:
    return [
        HumanLevel(name=row["name"], level=row["level"], frames=row["frames"], set_at=row["set_at"])
        for row in rows(LEVEL_RUNS)
        if row["game"] == game.slug and board_line(row["version"]) == board_line(game.version)
    ]


def play_counts(plays: list[Row], window: str) -> PlayCounts:
    modes = {row["mode"]: row for row in plays if row["window"] == window}
    return PlayCounts(
        campaign=modes["campaign"]["started"], endless=modes["endless"]["started"], won=modes["campaign"]["won"]
    )


def human_plays(table: LakeTable, game: CollectionGame) -> HumanPlays | None:
    plays = [row for row in rows(table) if row["game"] == game.slug]
    if not plays:
        return None
    windows = {window: play_counts(plays, window) for window in PLAY_WINDOWS}
    return HumanPlays(**windows, counted_at=max(row["measured_at"] for row in plays))

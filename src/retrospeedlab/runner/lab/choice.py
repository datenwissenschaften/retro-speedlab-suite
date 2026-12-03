from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import msgspec

from retrospeedlab.engine.collection import load_collection
from retrospeedlab.runner.game_config import GAME_CONFIG
from retrospeedlab.runner.rotation import SECONDS_PER_MINUTE, searched_seconds
from retrospeedlab.runner.settings import RunnerSettings
from retrospeedlab.search.settings import SearchConfig, load_config
from retrospeedlab.search.speedrun.journal import JOURNAL_FILE, Journal, last_progress
from retrospeedlab.search.speedrun.paths import tas_dir
from retrospeedlab.search.speedrun.record import RECORD_FILE, stored_record
from retrospeedlab.search.speedrun.stuck import STUCK_FILE, Stuck, load_stuck

SECONDS_PER_HOUR = 3600
LAST_LAB_RUN = ".agent-last-run"


@dataclass(slots=True, frozen=True)
class GameSearch:
    slug: str
    stagnant_seconds: float
    stuck: Stuck | None
    won: bool


def last_change(config: SearchConfig) -> float:
    lab_run = config.paths.lab_run.with_name(LAST_LAB_RUN)
    ended = lab_run.stat().st_mtime if lab_run.is_file() else 0.0
    return max(last_progress(tas_dir(config) / JOURNAL_FILE), ended)


def first_search(journal: Path) -> float | None:
    if not journal.is_file():
        return None
    history = msgspec.json.decode(journal.read_bytes(), type=Journal).history
    return datetime.fromisoformat(history[0].at).timestamp() if history else None


def stagnant_seconds(settings: RunnerSettings, slugs: list[str], slug: str, since: float | None, now: float) -> float:
    if since is None:
        return 0.0
    return searched_seconds(slugs, slug, settings.slots, settings.turn_minutes * SECONDS_PER_MINUTE, since, now)


def game_search(settings: RunnerSettings, slugs: list[str], config: Path, now: float) -> GameSearch:
    core = load_config(config)
    slug = core.game.id
    since = last_change(core) or first_search(tas_dir(core) / JOURNAL_FILE)
    return GameSearch(
        slug=slug,
        stagnant_seconds=stagnant_seconds(settings, slugs, slug, since, now),
        stuck=load_stuck(tas_dir(core) / STUCK_FILE),
        won=stored_record(tas_dir(core) / RECORD_FILE) is not None,
    )


def game_searches(settings: RunnerSettings, now: float) -> list[GameSearch]:
    slugs = [game.slug for game in load_collection(settings.collection).games]
    configs = [settings.working / slug / GAME_CONFIG for slug in slugs]
    return [game_search(settings, slugs, config, now) for config in configs if config.is_file()]


def stagnant_game(searches: list[GameSearch], stagnant_hours: int) -> GameSearch | None:
    stagnant = [search for search in searches if search.stagnant_seconds >= stagnant_hours * SECONDS_PER_HOUR]
    return max(stagnant, key=lambda search: (not search.won, search.stagnant_seconds)) if stagnant else None

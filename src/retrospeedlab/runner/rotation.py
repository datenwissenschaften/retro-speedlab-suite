import os
import sys
import time
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

import httpx
from loguru import logger

from retrospeedlab.engine.collection import load_collection
from retrospeedlab.engine.video import require_encoder
from retrospeedlab.runner.allocation import Allocation, static_workers
from retrospeedlab.runner.bandit import STATIC, SearchBandit, Turn, search_bandit
from retrospeedlab.runner.crash_loop import report_crash_loop
from retrospeedlab.runner.featured import featured_client, featured_game
from retrospeedlab.runner.game_config import GAME_CONFIG, OFF_TURN, Slot, write_game_config
from retrospeedlab.runner.schedule import ScheduledTurn, publish_schedule
from retrospeedlab.runner.settings import RunnerSettings, load_settings
from retrospeedlab.runner.turn import take_turn
from retrospeedlab.search.settings import SearchTurn, load_config
from retrospeedlab.search.speedrun.versions import retire_other_major
from retrospeedlab.search.ui.relay import API_URL, upload_key

SECONDS_PER_MINUTE = 60
BEST_RUNS = None


def search_command(slug: str, config: Path) -> list[str]:
    return [sys.executable, "-m", "retrospeedlab.runner", "search", slug, str(config)]


def turn_lineup(slugs: list[str], turn: int, slots: int) -> list[str | None]:
    if slots > len(slugs):
        raise ValueError(f"{slots} slots need at least as many games, the collection has {len(slugs)}")
    cycle = [*slugs, BEST_RUNS]
    return [cycle[(turn + index) % len(cycle)] for index in range(slots)]


def searched_seconds(slugs: list[str], slug: str, slots: int, turn_seconds: int, since: float, now: float) -> float:
    turns = range(int(since // turn_seconds), int(now // turn_seconds) + 1)
    return sum(
        min(now, (turn + 1) * turn_seconds) - max(since, turn * turn_seconds)
        for turn in turns
        if slug in turn_lineup(slugs, turn, slots)
    )


def searched(lineup: list[str | None]) -> list[str]:
    return [slug for slug in lineup if slug is not None]


def slot(settings: RunnerSettings, lineup: list[str | None], featured: str | None, slug: str) -> Slot:
    if slug not in lineup:
        return OFF_TURN
    return Slot(featured=slug == featured, policy=lineup.index(slug) < settings.policy_slots)


def schedule(slugs: list[str], turn: int, slots: int, turn_seconds: int) -> list[ScheduledTurn]:
    return [scheduled_turn(slugs, upcoming, slots, turn_seconds) for upcoming in range(turn, turn + len(slugs) + 1)]


def scheduled_turn(slugs: list[str], turn: int, slots: int, turn_seconds: int) -> ScheduledTurn:
    lineup = turn_lineup(slugs, turn, slots)
    moments = Turn(turn, turn_seconds)
    return ScheduledTurn(moments.moment(0), moments.moment(1), lineup[0] is BEST_RUNS, searched(lineup))


def on_stream(client: httpx.Client, lineup: list[str | None]) -> str | None:
    if lineup[0] is BEST_RUNS:
        logger.info("Best runs is on stream: replays of verified records while the turn's games search")
        return None
    return featured_game(client, searched(lineup))


def turn_allocations(bandit: SearchBandit, slugs: list[str], games: list[str], turn: Turn) -> dict[str, Allocation]:
    static = Allocation(STATIC, static_workers(bandit.settings.search.speedrun))
    return {slug: bandit.allocation(slug, turn) if slug in games else static for slug in slugs}


def search_turn(turn: Turn, games: list[str], slug: str, allocation: Allocation) -> SearchTurn | None:
    return SearchTurn(index=turn.index, arm=allocation.arm) if slug in games else None


def best_runs_until_next_turn(settings: RunnerSettings) -> None:
    slugs = [game.slug for game in load_collection(settings.collection).games]
    turn_seconds = settings.turn_minutes * SECONDS_PER_MINUTE
    upcoming = schedule(slugs, int(time.time() // turn_seconds), settings.slots, turn_seconds)
    best_runs = ScheduledTurn(datetime.now(UTC).isoformat(), upcoming[0].ends_at, True, upcoming[0].games)
    with featured_client(API_URL) as client:
        publish_schedule(client, upload_key(), [best_runs, *upcoming])


def take_turns(config: Path) -> None:
    settings = load_settings(config)
    require_encoder(settings.search.video.encoder)
    api_key = upload_key()
    slugs = [game.slug for game in load_collection(settings.collection).games]
    turn_seconds = settings.turn_minutes * SECONDS_PER_MINUTE
    bandit = search_bandit(settings)
    with featured_client(API_URL) as client:
        while True:
            turn, elapsed = divmod(time.time(), turn_seconds)
            lineup = turn_lineup(slugs, int(turn), settings.slots)
            games = searched(lineup)
            publish_schedule(client, api_key, schedule(slugs, int(turn), settings.slots, turn_seconds))
            logger.info(f"Turn of {', '.join(games)} for {(turn_seconds - elapsed) / SECONDS_PER_MINUTE:.0f} minutes")
            current = Turn(int(turn), turn_seconds)
            allocations = turn_allocations(bandit, slugs, games, current)
            featured = on_stream(client, lineup)
            configs = {
                slug: write_game_config(
                    settings,
                    slug,
                    slot(settings, lineup, featured, slug),
                    allocations[slug].workers,
                    search_turn(current, games, slug, allocations[slug]),
                    GAME_CONFIG,
                )
                for slug in slugs
            }
            for written in configs.values():
                retire_other_major(load_config(written), written.parent)
            take_turn(
                {slug: search_command(slug, configs[slug]) for slug in games},
                dict(os.environ),
                turn_seconds - elapsed,
                settings.search_restarts,
                partial(report_crash_loop, client, api_key, settings.search_restarts),
            )

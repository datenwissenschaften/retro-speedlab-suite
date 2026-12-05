from collections.abc import Callable
from datetime import UTC, datetime

import httpx
from loguru import logger
from zensical.extensions.macros import MacroEnv

from retrospeedlab.addresses import API_URL
from retrospeedlab.docs_site import live
from retrospeedlab.docs_site.agents import agent_numbers_table, lab_tile, lab_traces_table
from retrospeedlab.docs_site.cells import Table, Tile
from retrospeedlab.docs_site.engagement import engagement_table, plan_table
from retrospeedlab.docs_site.experiments import (
    bandit_table,
    experiments_tile,
    lab_experiments_table,
    promotion_dimensions_table,
    shorts_variants_table,
)
from retrospeedlab.docs_site.facts import RECORDS_RESTING, record_line, studio_lines
from retrospeedlab.docs_site.lake import (
    batch_tile,
    dag_runs_table,
    events_tile,
    lake_tile,
    layers_table,
    source_ingests_table,
    source_numbers_table,
    stream_table,
)
from retrospeedlab.docs_site.render import RESTING, quiet, stack_html, table_html, tiles_html
from retrospeedlab.docs_site.stack import issue_counts, live_groups
from retrospeedlab.docs_site.supporters import supporters_table, supporters_tile
from retrospeedlab.engine.collection import GAMES_COLLECTION, load_collection

TIMEOUT_SECONDS = 20
API = live.Api(httpx.Client(base_url=API_URL, timeout=TIMEOUT_SECONDS))
READ_AT = datetime.now(UTC)

TABLES: dict[str, Callable[[], Table]] = {
    "lake-layers": lambda: layers_table(live.platform(API)),
    "stream": lambda: stream_table(live.platform(API), READ_AT),
    "dag-runs": lambda: dag_runs_table(live.platform(API), READ_AT),
    "source-numbers": lambda: source_numbers_table(live.platform(API)),
    "source-ingests": lambda: source_ingests_table(live.platform(API), READ_AT),
    "bandit": lambda: bandit_table(live.bandit(API)),
    "promotion-dimensions": lambda: promotion_dimensions_table(live.promotion_dimensions(API)),
    "shorts-variants": lambda: shorts_variants_table(live.promotion_variants(API)),
    "lab-experiments": lambda: lab_experiments_table(live.lab_experiments(API), live.titles(API), READ_AT),
    "engagement": lambda: engagement_table(live.engagement(API).experiments),
    "experiment-plan": lambda: plan_table(live.engagement(API).plan),
    "supporters": lambda: supporters_table(live.supporters(API), READ_AT),
    "agent-numbers": lambda: agent_numbers_table(live.lab_runs(API)),
    "lab-traces": lambda: lab_traces_table(live.lab_traces(API), live.titles(API), READ_AT),
}
TILES: list[Callable[[], Tile]] = [
    lambda: lake_tile(live.platform(API)),
    lambda: events_tile(live.platform(API)),
    lambda: batch_tile(live.platform(API)),
    lambda: experiments_tile(live.lab_experiments(API), live.engagement(API).experiments),
    lambda: lab_tile(live.lab_runs(API)),
    lambda: supporters_tile(live.supporters(API)),
]


def analytics_table(name: str) -> str:
    if name not in TABLES:
        raise KeyError(f"No live table is called {name}")
    try:
        return table_html(TABLES[name]())
    except live.UNREADABLE as failure:
        logger.warning("The analytics table {} rests: {}", name, failure)
        return quiet(RESTING)


def read_tile(load: Callable[[], Tile]) -> Tile | None:
    try:
        return load()
    except live.UNREADABLE as failure:
        logger.warning("An analytics tile rests: {}", failure)
        return None


def analytics_tiles() -> str:
    return tiles_html([read_tile(load) for load in TILES], READ_AT)


def tech_stack_numbers() -> str:
    try:
        stack = live.tech_stack(API)
    except live.UNREADABLE as failure:
        logger.warning("The tech stack numbers rest: {}", failure)
        return quiet("The live numbers are resting right now; they come back with the API.")
    return stack_html(stack.module, issue_counts(stack.numbers), live_groups(stack))


def studio_facts() -> str:
    count = len(load_collection(GAMES_COLLECTION).games)
    try:
        records = record_line(live.games(API))
    except live.UNREADABLE as failure:
        logger.warning("The studio's live record numbers rest: {}", failure)
        records = RECORDS_RESTING
    return "\n\n".join([*studio_lines(count), records])


def games_table() -> str:
    rows = [
        f"| {game.number} | {game.title} | {game.genre} | {game.version} |"
        for game in load_collection(GAMES_COLLECTION).games
    ]
    return "\n".join(["| # | Title | Genre | Version |", "| --: | --- | --- | --- |", *rows])


def define_env(env: MacroEnv) -> None:
    for macro in (analytics_table, analytics_tiles, tech_stack_numbers, games_table, studio_facts):
        env.macro(macro)

import httpx
from loguru import logger
from zensical.extensions.macros import MacroEnv

from retrospeedlab.addresses import API_URL
from retrospeedlab.docs_site import live
from retrospeedlab.docs_site.facts import RECORDS_RESTING, record_line, studio_lines
from retrospeedlab.engine.collection import GAMES_COLLECTION, load_collection

TIMEOUT_SECONDS = 20
API = live.Api(httpx.Client(base_url=API_URL, timeout=TIMEOUT_SECONDS))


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
    for macro in (games_table, studio_facts):
        env.macro(macro)

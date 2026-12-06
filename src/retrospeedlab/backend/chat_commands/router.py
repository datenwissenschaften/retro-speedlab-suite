from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import GAMES_URL, TWITCH_CHANNEL, WWW_URL
from retrospeedlab.utm import utm_link

from ..config import DISCORD
from ..database import get_session, utc_now
from ..games.collection import COLLECTION, current_run
from ..highscores.router import lake_board
from ..lab_runs.router import summaries
from ..lakehouse.serving import game_runs
from ..live.router import read_speedrun
from ..reports.model import Report
from ..tech_stack.model import CollectionGame
from ..upload_key import require_chat_key
from .game_lines import COMMANDS, leaderboard_line, named_game, now_line, record_line, unknown_game_line, vs_line
from .ideas import send_idea
from .lines import how_line, lab_line, stats_line

router = APIRouter(
    prefix="/chat",
    tags=["chat"],
    default_response_class=PlainTextResponse,
    dependencies=[Depends(require_chat_key)],
)
SessionDependency = Annotated[Session, Depends(get_session)]
GameQuery = Annotated[str, Query(max_length=100)]
CHANNEL_URL = f"https://www.twitch.tv/{TWITCH_CHANNEL}"
UTM_SOURCE = "twitch"
CAMPAIGN = "command"


def command_link(url: str, command: str) -> str:
    return utm_link(url, UTM_SOURCE, CAMPAIGN, command)


def asked_game(wanted: str) -> CollectionGame | None:
    return named_game(wanted if wanted.strip() else read_speedrun().game.id, COLLECTION.games)


@router.get("/how")
def read_how() -> str:
    return how_line(read_speedrun().game.title, command_link(f"{WWW_URL}/how-it-works", "how"))


@router.get("/stats")
def read_stats() -> str:
    return stats_line(read_speedrun(), command_link(f"{WWW_URL}/progress", "stats"))


@router.get("/now")
def read_now() -> str:
    return now_line(read_speedrun(), utc_now(), command_link(f"{WWW_URL}/progress", "now"))


@router.get("/help")
def read_help() -> str:
    return COMMANDS


@router.get("/record")
def read_record(game: GameQuery) -> str:
    found = asked_game(game)
    if found is None:
        return unknown_game_line(game, command_link(f"{WWW_URL}/progress", "record"))
    runs = game_runs()
    run = current_run(runs[found.slug] if found.slug in runs else None, found)
    return record_line(found, run, utc_now(), command_link(f"{WWW_URL}/progress", "record"))


@router.get("/vs")
def read_vs(game: GameQuery) -> str:
    found = asked_game(game)
    if found is None:
        return unknown_game_line(game, command_link(f"{WWW_URL}/progress", "vs"))
    return vs_line(lake_board(found, game_runs()), command_link(f"{GAMES_URL}/{found.slug}/", "vs"))


@router.get("/leaderboard")
def read_leaderboard() -> str:
    found = asked_game("")
    link = command_link(f"{WWW_URL}/boards", "leaderboard")
    if found is None:
        return f"The game on stream has no board yet. {link}"
    return leaderboard_line(lake_board(found, game_runs()), link)


@router.get("/idea")
async def post_idea(
    user: Annotated[str, Query(pattern=r"^[A-Za-z0-9_]{1,25}$")], text: Annotated[str, Query(max_length=400)]
) -> str:
    return await send_idea(DISCORD, user, text, CHANNEL_URL)


@router.get("/lab")
def read_lab(session: SessionDependency) -> str:
    runs = summaries(session)
    link = command_link(f"{WWW_URL}/progress", "lab")
    if not runs:
        return lab_line(runs, None, link)
    report = session.scalars(
        select(Report).where(Report.game == runs[0].game, Report.name == f"{runs[0].stamp}.md")
    ).one_or_none()
    return lab_line(runs, None if report is None else report.headline, link)

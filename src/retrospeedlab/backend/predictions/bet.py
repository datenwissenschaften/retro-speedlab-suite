from pathlib import Path

from pydantic import AwareDatetime, BaseModel, ConfigDict
from sqlalchemy.orm import Session

from ..chat_commands.game_lines import cleared_levels
from ..database import engine
from ..games.runs import reported_run
from ..live.speedrun import Speedrun

TITLE_LIMIT = 45
RECORD_QUESTION = "Does the AI beat its record within the hour?"
NEXT_LEVEL_QUESTION = "Does the AI clear the next level in 1 hour?"
PARTIAL_SUFFIX = ".partial"


class Bet(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    game: str
    title: str
    yes: str
    no: str
    voting_ends: AwareDatetime
    deadline: AwareDatetime
    cleared: int
    won: bool
    seconds: float


def ai_run(game: str) -> Speedrun | None:
    with Session(engine) as session:
        reported = reported_run(session, game)
    return None if reported is None else Speedrun.model_validate(reported)


def question(run: Speedrun) -> str:
    if run.won or cleared_levels(run) >= len(run.levels):
        return RECORD_QUESTION
    named = f"Does the AI clear {run.levels[cleared_levels(run)].name} within the hour?"
    return named if len(named) <= TITLE_LIMIT else NEXT_LEVEL_QUESTION


def improved(bet: Bet, run: Speedrun | None) -> bool:
    if run is None:
        return False
    if run.won:
        return not bet.won or run.seconds < bet.seconds
    return cleared_levels(run) > bet.cleared


def stored_bet(path: Path) -> Bet | None:
    path.parent.mkdir(parents=True, exist_ok=True)
    return Bet.model_validate_json(path.read_bytes()) if path.is_file() else None


def keep_bet(path: Path, bet: Bet | None) -> None:
    if bet is None:
        path.unlink(missing_ok=True)
        return
    partial = path.with_name(path.name + PARTIAL_SUFFIX)
    partial.write_text(bet.model_dump_json(), encoding="utf-8")
    partial.replace(path)

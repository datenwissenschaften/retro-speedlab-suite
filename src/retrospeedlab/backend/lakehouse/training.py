from datetime import datetime

from pydantic import BaseModel

from .lake import SEARCH_TURNS, SEARCH_WORKER_KINDS, TRAINING_ROUNDS, models, of_game

SERVED_TURNS = 60


class SearchTurn(BaseModel):
    turn: int
    arm: str
    game_version: str
    started_at: datetime
    ended_at: datetime | None
    running: bool
    minutes: int
    frames_saved: int
    frames_saved_per_hour: float
    attempts_per_second: float | None
    best_seconds: float | None
    new_records: int
    crossings: int
    stuck_states: int | None


class WorkerKind(BaseModel):
    turn: int
    kind: str
    arm: str
    workers: int | None
    minutes: int
    frames_saved_per_worker_second: float | None
    worker_share: float | None


class SearchTurns(BaseModel):
    game: str
    turns: list[SearchTurn]
    kinds: list[WorkerKind]


class TrainingRound(BaseModel):
    round: int
    reward: float | None
    reward_trend: float | None
    exits: float | None
    episodes: float | None
    exit_rate: float | None
    entropy: float | None
    explained_variance: float | None
    loss: float | None


class Training(BaseModel):
    game: str
    game_version: str | None
    started_at: datetime | None
    ended_at: datetime | None
    rounds: list[TrainingRound]


def search_turns(game: str) -> SearchTurns:
    turns = sorted(models(SearchTurn, of_game(SEARCH_TURNS, game)), key=lambda turn: turn.turn)[-SERVED_TURNS:]
    served = {turn.turn for turn in turns}
    kinds = [kind for kind in models(WorkerKind, of_game(SEARCH_WORKER_KINDS, game)) if kind.turn in served]
    return SearchTurns(game=game, turns=turns, kinds=sorted(kinds, key=lambda kind: (kind.turn, kind.kind)))


def training(game: str) -> Training:
    found = of_game(TRAINING_ROUNDS, game)
    rounds = sorted(models(TrainingRound, found), key=lambda item: item.round)
    if not found:
        return Training(game=game, game_version=None, started_at=None, ended_at=None, rounds=[])
    first = found[0]
    return Training(
        game=game,
        game_version=first["game_version"],
        started_at=first["started_at"],
        ended_at=first["ended_at"],
        rounds=rounds,
    )

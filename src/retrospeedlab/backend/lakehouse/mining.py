from datetime import datetime

from pydantic import BaseModel

from .lake import (
    BOARD_HISTORY,
    HUMANS_VS_AI,
    LEVEL_HISTORY,
    LEVEL_SEGMENTS,
    MINING_SUMMARY,
    POSITION_HEATMAP,
    RAM_HEATMAP,
    SPLIT_COMPARISON,
    VERIFICATION_STATS,
    Row,
    models,
    of_game,
    rows,
)


class MinedRecord(BaseModel):
    record: str
    version: str
    cartridge_version: str
    labels: list[str]
    frames: int
    pieces: int
    identical_pieces: int
    replays_identically: bool
    costliest_level: str
    costliest_frames: int
    costliest_share: float
    costliest_piece_segment: int
    costliest_piece_level: str
    costliest_piece_frames: int
    mined_at: datetime


class LevelSegment(BaseModel):
    segment: int
    level: str
    entered: str
    reached: str
    won: bool
    first_frame: int
    frames: int
    share: float
    identical: bool


class LevelPoint(BaseModel):
    level: str
    position: int
    at: datetime
    frames: int
    first_frames: int


class PositionCell(BaseModel):
    level: str
    cell_x: int
    cell_y: int
    cell_pixels: int
    frames: int


class RamCell(BaseModel):
    level: str
    label: str
    value: int
    width: int
    frames: int


class Mining(BaseModel):
    game: str
    record: MinedRecord | None
    segments: list[LevelSegment]
    history: list[LevelPoint]
    positions: list[PositionCell]
    ram: list[RamCell]


class BoardPoint(BaseModel):
    side: str
    holder: str
    version: str | None
    at: datetime
    frames: int


class HumanRun(BaseModel):
    version: str
    name: str
    frames: int
    seconds: float
    set_at: datetime
    place: int
    ai_frames: int | None
    gap_frames: int | None
    status: str


class LevelComparison(BaseModel):
    level_index: int
    level: str | None
    ai_frames: int | None
    human_best_frames: int | None
    human_median_frames: int | None
    humans: int


class Verification(BaseModel):
    game: str
    side: str
    replays: int
    verified: int
    rejected: int
    unserved: int
    no_inputs: int
    last_replayed_at: datetime


class HumansVsAi(BaseModel):
    game: str
    board_history: list[BoardPoint]
    humans: list[HumanRun]
    splits: list[LevelComparison]
    verification: list[Verification]


def mined_record(game: str) -> MinedRecord | None:
    found = models(MinedRecord, of_game(MINING_SUMMARY, game))
    return found[0] if found else None


def mining(game: str) -> Mining:
    history = models(LevelPoint, of_game(LEVEL_HISTORY, game))
    return Mining(
        game=game,
        record=mined_record(game),
        segments=sorted(models(LevelSegment, of_game(LEVEL_SEGMENTS, game)), key=lambda piece: piece.segment),
        history=sorted(history, key=lambda point: (point.position, point.at)),
        positions=models(PositionCell, of_game(POSITION_HEATMAP, game)),
        ram=models(RamCell, of_game(RAM_HEATMAP, game)),
    )


def verifications(found: list[Row]) -> list[Verification]:
    return sorted(models(Verification, found), key=lambda stats: (stats.game, stats.side))


def humans_vs_ai(game: str) -> HumansVsAi:
    return HumansVsAi(
        game=game,
        board_history=sorted(models(BoardPoint, of_game(BOARD_HISTORY, game)), key=lambda point: point.at),
        humans=sorted(models(HumanRun, of_game(HUMANS_VS_AI, game)), key=lambda run: run.place),
        splits=sorted(models(LevelComparison, of_game(SPLIT_COMPARISON, game)), key=lambda split: split.level_index),
        verification=verifications(of_game(VERIFICATION_STATS, game)),
    )


def verification() -> list[Verification]:
    return verifications(rows(VERIFICATION_STATS))

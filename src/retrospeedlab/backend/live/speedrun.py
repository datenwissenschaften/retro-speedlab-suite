from datetime import datetime

from pydantic import BaseModel


class Segment(BaseModel):
    state: str
    frames: int


class Level(BaseModel):
    name: str
    states: list[str]


class Split(BaseModel):
    level: str
    seconds: float
    level_seconds: float
    first_seconds: float


class LevelPractice(BaseModel):
    reached: str
    pieces: int
    frames: int
    seconds: float
    beaten: bool
    loaded: bool
    details: dict[str, int]


class Game(BaseModel):
    id: str
    title: str
    version: str
    collection: str
    category: str


class Timing(BaseModel):
    power_on_seconds: float
    start_seconds: float | None
    start_frame: int | None


class MovieSegment(BaseModel):
    state: str
    reached: str
    start_frame: int
    frames: int


class Movie(BaseModel):
    version: str
    frames: int
    seconds: float
    frame_rate: float
    part: str
    segments: list[MovieSegment]


class ReelClip(Movie):
    number: int
    video: str


class Stuck(BaseModel):
    state: str
    since: datetime
    searches: int


class HistoryPoint(BaseModel):
    at: datetime
    seconds: float


class Speedrun(BaseModel):
    game: Game
    frames: int
    seconds: float
    frame_rate: float
    timing: Timing
    segments: list[Segment]
    splits: list[Split]
    levels: list[Level]
    opening: str
    reached: str
    won: bool
    searching: str
    goals: dict[str, str]
    stuck: Stuck | None
    movie: Movie | None
    reel: list[ReelClip]
    practice: dict[str, LevelPractice]
    history: list[HistoryPoint]
    closest: dict[str, int]
    updated_at: datetime

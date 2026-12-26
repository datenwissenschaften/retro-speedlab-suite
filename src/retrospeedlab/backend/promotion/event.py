from dataclasses import dataclass
from pathlib import Path

RECORD = "record"
WON = "won"
NEW_GAME = "new_game"
LAB = "lab"
WEEKLY = "weekly"
SPOTLIGHT = "spotlight"
STORY = "story"


@dataclass(slots=True, frozen=True)
class Footage:
    video: Path
    seconds: float
    level_start: float
    final: bool
    title: str
    saved: float | None


@dataclass(slots=True, frozen=True)
class Soundtrack:
    music: Path
    start: float
    bpm: float


@dataclass(slots=True, frozen=True)
class PromotionEvent:
    key: str
    kind: str
    game: str | None
    facts: list[str]
    link: str
    footage: Footage | None

    @property
    def fact_text(self) -> str:
        return "\n".join(f"- {fact}" for fact in self.facts)

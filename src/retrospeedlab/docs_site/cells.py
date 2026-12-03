from dataclasses import dataclass
from typing import Literal

type Tone = Literal["good", "bad", "neutral", "waiting"]

TONES: dict[str, Tone] = {
    "better": "good",
    "worse": "bad",
    "no clear change": "neutral",
    "not enough data yet": "waiting",
    "gathering data": "waiting",
    "sample ratio mismatch": "bad",
    "success": "good",
    "failed": "bad",
    "running": "good",
    "queued": "waiting",
    "decided": "neutral",
    "deployed": "good",
    "notes": "neutral",
    "rejected": "bad",
}
LABELS = {"success": "succeeded", "failed": "failed", "deployed": "shipped", "notes": "notes only"}
CLEAR = frozenset({"better", "worse"})


@dataclass(slots=True, frozen=True)
class Pill:
    text: str
    tone: Tone


@dataclass(slots=True, frozen=True)
class Bar:
    text: str
    share: float


type Cell = str | Pill | Bar


@dataclass(slots=True, frozen=True)
class Column:
    label: str
    numeric: bool


@dataclass(slots=True, frozen=True)
class Table:
    columns: list[Column]
    rows: list[list[Cell]]
    empty: str
    takeaway: str | None
    note: str | None


@dataclass(slots=True, frozen=True)
class Tile:
    label: str
    value: str
    detail: str


def pill(state: str) -> Pill:
    if state not in TONES:
        raise ValueError(f'No tone for the state "{state}"')
    return Pill(LABELS[state] if state in LABELS else state, TONES[state])


def bar(text: str, value: float, largest: float) -> Bar:
    return Bar(text, value / largest if largest > 0 else 0)


def text(label: str) -> Column:
    return Column(label, False)


def number(label: str) -> Column:
    return Column(label, True)

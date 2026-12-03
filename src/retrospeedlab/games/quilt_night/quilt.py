from dataclasses import dataclass

from retrospeedlab.games.quilt_night.cloth import Point


@dataclass(slots=True, frozen=True)
class Flier:
    kind: int
    x: int
    y: int
    heading: int
    speed: int


@dataclass(slots=True, frozen=True)
class Snip:
    column: int
    row: int
    hand: int
    heading: int


@dataclass(slots=True, frozen=True)
class Pane:
    column: int
    row: int
    width: int
    height: int


@dataclass(slots=True, frozen=True)
class Quilt:
    name: str
    tagline: str
    pattern: int
    goal: int
    spool: int
    fliers: tuple[Flier, ...]
    snips: tuple[Snip, ...]
    snip_speed: int
    pins: tuple[Point, ...]
    panes: tuple[Pane, ...]

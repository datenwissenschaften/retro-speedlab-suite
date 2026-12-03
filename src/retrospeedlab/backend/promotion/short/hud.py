from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel

from .clock import BRASS, FINAL, FONT, GREEN, INK
from .timeline import Cut

LAYOUTS = Path(__file__).resolve().parent / "hud.yaml"
GAME_WIDTH = 256
GAME_HEIGHT = 240
LEAD_SECONDS = 0.25
EDGE_SECONDS = 0.05
PLATE_FONT_SIZE = 8
PAD = 1
NATIVE = f"scale={GAME_WIDTH}:{GAME_HEIGHT}:flags=neighbor"

Box = tuple[int, int, int, int]


class Overlay(BaseModel):
    seconds: float
    boxes: list[Box]


class Hud(BaseModel):
    fill: str
    always: list[Box]
    start: Overlay
    finish: Overlay


@cache
def layouts() -> dict[str, Hud]:
    return {game: Hud.model_validate(layout) for game, layout in yaml.safe_load(LAYOUTS.read_text()).items()}


def hud_of(game: str) -> Hud:
    known = layouts()
    if game not in known:
        raise ValueError(f"No in-game timer layout for {game}, so its Short would show an unverified time")
    return known[game]


def shown(window: tuple[float, float] | None, offset: float) -> str:
    return "" if window is None else f":enable='between(t+{offset:.3f},{window[0]:.3f},{window[1]:.3f})'"


def drawn(box: Box, fill: str, window: tuple[float, float] | None, offset: float) -> str:
    x, y, width, height = box
    return f"drawbox=x={x}:y={y}:w={width}:h={height}:color={fill}:t=fill{shown(window, offset)}"


def plated(box: Box, window: tuple[float, float], offset: float) -> list[str]:
    x, y, width, height = box
    return [
        drawn(box, INK, window, offset),
        f"drawbox=x={x}:y={y}:w={width}:h={height}:color={BRASS}:t=1{shown(window, offset)}",
    ]


def verified(box: Box, window: tuple[float, float], offset: float) -> list[str]:
    x, y, width, height = box
    label = (
        f"drawtext=fontfile='{FONT.as_posix()}':textfile='{FINAL}':fontsize={PLATE_FONT_SIZE}:fontcolor={GREEN}:"
        f"x={x}+({width}-tw)/2:y={y}+({height}-th)/2{shown(window, offset)}"
    )
    return [*plated(box, window, offset), label]


def timed(boxes: list[Box], window: tuple[float, float]) -> list[tuple[Box, tuple[float, float]]]:
    return [((x - PAD, y - PAD, width + 2 * PAD, height + 2 * PAD), window) for x, y, width, height in boxes]


def finished(hud: Hud, boundary: float) -> list[tuple[Box, tuple[float, float]]]:
    return timed(hud.finish.boxes, (boundary - hud.finish.seconds - LEAD_SECONDS, boundary + EDGE_SECONDS))


def started(hud: Hud, cut: Cut) -> list[tuple[Box, tuple[float, float]]]:
    return timed(hud.start.boxes, (cut.level_start - EDGE_SECONDS, cut.level_start + hud.start.seconds + LEAD_SECONDS))


def earlier(hud: Hud, cut: Cut) -> list[tuple[Box, tuple[float, float]]]:
    return finished(hud, cut.level_start) if cut.level_start > 0 else []


def ending(hud: Hud, cut: Cut) -> list[tuple[Box, tuple[float, float]]]:
    return [] if cut.final else finished(hud, cut.end)


def windows(hud: Hud, cut: Cut) -> list[tuple[Box, tuple[float, float]]]:
    return started(hud, cut) + earlier(hud, cut) + ending(hud, cut)


def masks(hud: Hud, cut: Cut, offset: float) -> str:
    always = [drawn(box, hud.fill, None, offset) for box in hud.always]
    starts = [drawn(box, hud.fill, window, offset) for box, window in started(hud, cut)]
    plates = [part for box, window in earlier(hud, cut) for part in plated(box, window, offset)]
    labels = [part for box, window in ending(hud, cut) for part in verified(box, window, offset)]
    return ",".join([NATIVE, *always, *starts, *plates, *labels])

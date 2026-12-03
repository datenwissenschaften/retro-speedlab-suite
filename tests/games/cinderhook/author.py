from dataclasses import dataclass
from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.engine.route import Route
from retrospeedlab.games.cinderhook import cartridge
from retrospeedlab.games.cinderhook.boss import hits_taken
from retrospeedlab.games.cinderhook.codes import DYING, PLAY, ROPE_TAUT, WIN
from retrospeedlab.games.cinderhook.layout import FURTHEST, GROUNDED, MODE, ROPE, STAGE
from retrospeedlab.games.cinderhook.motion import hero_pixel
from retrospeedlab.games.cinderhook.stages import BOSS_STAGE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.speedrun.cinderhook import ACTIONS
from retrospeedlab.games.speedrun.routes import compressed, format_route, load_route, route_frames

BUCKET = 48
PER_BUCKET = 3
TAUT_BONUS = 24
GROUND_BONUS = 12
LOW_LINE = 176
LOW_PENALTY = 4
HIT_SCORE = 100_000
REPORT_EVERY = 40
PRESSES = tuple((name, tuple(buttons_of(names) for names in press)) for name, press in ACTIONS.items())

app = typer.Typer()


@dataclass(slots=True)
class Line:
    ram: bytearray
    presses: list[str]


def score(ram: bytearray) -> int:
    x, y = hero_pixel(ram)
    if ram[STAGE] == BOSS_STAGE:
        return hits_taken(ram) * HIT_SCORE - abs(y - 120) - ram[GROUNDED] * GROUND_BONUS
    bonus = TAUT_BONUS * (ram[ROPE] == ROPE_TAUT) + GROUND_BONUS * ram[GROUNDED]
    return word(ram, FURTHEST) + x + bonus - max(0, y - LOW_LINE) * LOW_PENALTY


def advance(line: Line, name: str, press: tuple[tuple[bool, ...], ...], stage: int) -> Line | None:
    ram = bytearray(line.ram)
    names = ACTIONS[name]
    for index, buttons in enumerate(press):
        cartridge.step(ram, buttons)
        if ram[MODE] == DYING:
            return None
        if ram[STAGE] != stage or ram[MODE] != PLAY:
            return Line(ram, line.presses + list(names[: index + 1]))
    return Line(ram, line.presses + list(names))


def done(line: Line, stage: int) -> bool:
    return line.ram[STAGE] != stage or line.ram[MODE] not in (PLAY, DYING)


def chosen(found: dict[tuple[int, ...], Line], beam: int) -> list[Line]:
    ranked = sorted(found.values(), key=lambda line: score(line.ram), reverse=True)
    keep = ranked[: beam // 2]
    counts: dict[int, int] = {}
    for line in ranked[beam // 2 :]:
        bucket = hero_pixel(line.ram)[0] // BUCKET
        if counts.get(bucket, 0) < PER_BUCKET and len(keep) < beam:
            counts[bucket] = counts.get(bucket, 0) + 1
            keep.append(line)
    return keep


def key(ram: bytearray) -> tuple[int, ...]:
    x, y = hero_pixel(ram)
    return x // 3, y // 3, ram[ROPE], ram[GROUNDED]


def search_stage(start: bytearray, beam: int, steps: int) -> tuple[list[str], bool]:
    stage = start[STAGE]
    frontier = [Line(start, [])]
    for step in range(steps):
        found: dict[tuple[int, ...], Line] = {}
        for line in frontier:
            for name, press in PRESSES:
                child = advance(line, name, press, stage)
                if child is None:
                    continue
                if done(child, stage):
                    logger.info(f"Cleared stage {stage + 1} after {len(child.presses)} frames")
                    return child.presses, True
                found.setdefault(key(child.ram), child)
        if not found:
            logger.warning(f"Every line died at step {step}")
            return frontier[0].presses, False
        frontier = chosen(found, beam)
        if step % REPORT_EVERY == 0:
            logger.info(f"stage {stage + 1} step {step}: x {hero_pixel(frontier[0].ram)[0]}")
    logger.warning(f"Stage {stage + 1} was not cleared within {steps} steps")
    return frontier[0].presses, False


def replayed(route: Route) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    for buttons in route_frames(route):
        cartridge.step(ram, buttons)
    return ram


def settled(route: Route) -> Route:
    ram = replayed(route)
    waits = 0
    while ram[MODE] not in (PLAY, WIN):
        cartridge.step(ram, buttons_of(""))
        waits += 1
    return route + ((("", waits),) if waits else ())


@app.command()
def author(prefix: Path, output: Path, stages: int, beam: int, steps: int) -> None:
    route = settled(load_route(prefix))
    for _ in range(stages):
        presses, cleared = search_stage(replayed(route), beam, steps)
        route = route + compressed(presses)
        if cleared:
            route = settled(route)
        output.write_text(format_route(route), encoding="utf-8")
        logger.info(f"Saved {output} with {sum(frames for _, frames in route)} frames")
        if not cleared:
            raise RuntimeError(f"The search stopped short; {output} holds its best line")


if __name__ == "__main__":
    app()

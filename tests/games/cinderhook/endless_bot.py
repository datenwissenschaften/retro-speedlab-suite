from collections.abc import Iterable
from dataclasses import dataclass
from itertools import chain, repeat
from pathlib import Path

import yaml

from retrospeedlab.engine.route import Route, parse_route
from retrospeedlab.games.cinderhook import cartridge
from retrospeedlab.games.cinderhook.anchors import mend_anchors
from retrospeedlab.games.cinderhook.camera import snap_camera
from retrospeedlab.games.cinderhook.checkpoints import place_hero
from retrospeedlab.games.cinderhook.codes import CLEAR, DYING, PLAY
from retrospeedlab.games.cinderhook.courses import current_course
from retrospeedlab.games.cinderhook.endless_levels import FINAL_WIDTH, LIBRARY, Chunk, chosen_chunks, top_of
from retrospeedlab.games.cinderhook.layout import (
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    FURTHEST,
    GROUNDED,
    MODE,
    STAGE,
    STAGE_CLOCK,
)
from retrospeedlab.games.cinderhook.motion import hero_pixel
from retrospeedlab.games.cinderhook.stages import BOSS_STAGE
from retrospeedlab.games.cinderhook.terrain import HALF, START_COLUMN
from retrospeedlab.games.cinderhook.tuning import HERO_HALF_HEIGHT, TILE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.speedrun.routes import format_route
from tests.games.cinderhook.helpers import press

RECIPES = Path(__file__).parent / "endless_recipes.yaml"
SEEDS = tuple(range(0, 24 * 2741, 2741))
NUMBERS = tuple(range(14))
INTRO_LIMIT = 400
STEP_SEPARATOR = ", "
SETTLE_FRAMES = 60


@dataclass(slots=True, frozen=True)
class Junction:
    seed: int
    number: int
    chunk: int
    following: int
    start: int
    end: int
    stop: int


def library_index(chunk: Chunk) -> int:
    return next(index for index, each in enumerate(LIBRARY) if each is chunk)


def width(chunk: Chunk) -> int:
    return sum(piece.width for piece in chunk.pieces)


def junctions(seed: int, number: int) -> tuple[Junction, ...]:
    chunks = chosen_chunks(seed, number)
    found: list[Junction] = []
    column = 0
    for index, chunk in enumerate(chunks):
        following = library_index(chunks[index + 1]) if index + 1 < len(chunks) else len(LIBRARY)
        landing = chunks[index + 1].pieces[0].width if index + 1 < len(chunks) else FINAL_WIDTH
        end = column + width(chunk)
        found.append(Junction(seed, number, library_index(chunk), following, column, end, end + landing))
        column = end
    return tuple(found)


def endless_level(seed: int, number: int) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, True)
    press(ram, "SELECT", 1)
    set_word(ram, ENDLESS_SEED, seed)
    set_word(ram, ENDLESS_CLEARED, number)
    ram[STAGE] = number % BOSS_STAGE
    for _ in range(INTRO_LIMIT):
        if ram[MODE] == PLAY:
            return ram
        press(ram, "", 1)
    raise RuntimeError(f"Endless level {number} of seed {seed} never started")


def posed(junction: Junction) -> bytearray:
    ram = endless_level(junction.seed, junction.number)
    x = (junction.start + START_COLUMN) * TILE + HALF
    place_hero(ram, x, top_of(LIBRARY[junction.chunk].pieces[0]) * TILE - HERO_HALF_HEIGHT)
    set_word(ram, STAGE_CLOCK, 0)
    set_word(ram, FURTHEST, x)
    mend_anchors(ram)
    snap_camera(ram, current_course(ram))
    return ram


def reached(ram: bytearray, junction: Junction) -> bool:
    x = hero_pixel(ram)[0]
    landed = ram[GROUNDED] and (junction.end + 1) * TILE <= x < junction.stop * TILE
    return ram[MODE] == CLEAR or bool(landed)


def crossed(ram: bytearray, junction: Junction, inputs: Iterable[tuple[bool, ...]]) -> bool:
    for buttons in chain(inputs, repeat(buttons_of(""), SETTLE_FRAMES)):
        cartridge.step(ram, buttons)
        if ram[MODE] == DYING:
            return False
        if reached(ram, junction):
            return True
    return False


def chunk_key(junction: Junction) -> str:
    return str(junction.chunk)


def pair_key(junction: Junction) -> str:
    return f"{junction.chunk}>{junction.following}"


def recipe_for(recipes: dict[str, Route], junction: Junction) -> Route:
    if pair_key(junction) in recipes:
        return recipes[pair_key(junction)]
    return recipes[chunk_key(junction)]


def level_set() -> tuple[Junction, ...]:
    return tuple(junction for seed in SEEDS for number in NUMBERS for junction in junctions(seed, number))


def load_recipes() -> dict[str, Route]:
    stored: dict[str, str] = yaml.safe_load(RECIPES.read_text(encoding="utf-8"))
    return {key: parse_route(text.replace(STEP_SEPARATOR, "\n")) for key, text in stored.items()}


def save_recipes(recipes: dict[str, Route]) -> None:
    stored = {key: format_route(route).strip().replace("\n", STEP_SEPARATOR) for key, route in recipes.items()}
    RECIPES.write_bytes(yaml.safe_dump(stored, width=1 << 16).encode())

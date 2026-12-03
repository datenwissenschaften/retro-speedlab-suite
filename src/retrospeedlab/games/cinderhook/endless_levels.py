from dataclasses import dataclass
from functools import lru_cache

from retrospeedlab.games.cinderhook.stages import BOSS_STAGE, OPENINGS
from retrospeedlab.games.cinderhook.terrain import (
    Brazier,
    Course,
    Feature,
    Piece,
    check_course,
    course,
    ground_of,
    roof,
)
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

REST_WIDTH = 10
REST_LIMIT = 16
GROUND_TOP = 21
FINAL_WIDTH = 30
FIRST_CHUNKS = 3
CHUNK_EVERY = 2
MAX_CHUNKS = 8
TIER_EVERY = 2
TIER_SPAN = 2
TOP_TIER = BOSS_STAGE - 1
SPACING_EVERY = 3
MAX_SPACING = 4
CACHED_LEVELS = 8
HINT = "HOW FAR CAN ONE FUSE BURN?"


@dataclass(slots=True, frozen=True)
class Chunk:
    tier: int
    pieces: tuple[Piece, ...]
    top: int
    landing: int


def resting(piece: Piece) -> bool:
    plain = all(isinstance(each, Brazier) for each in piece.features[1:])
    return plain and piece.width >= REST_WIDTH and ground_of(piece) is not None


def top_of(piece: Piece) -> int:
    ground = ground_of(piece)
    if ground is None:
        raise ValueError(f"A piece of width {piece.width} is not a roof")
    return ground.y


def trimmed(piece: Piece) -> Piece:
    width = min(piece.width, REST_LIMIT)
    return roof(width, top_of(piece), *(each for each in piece.features[1:] if each.x < width))


def chunks_of(tier: int, stage: Course) -> tuple[Chunk, ...]:
    pieces = stage.pieces
    rests = [index for index, piece in enumerate(pieces) if resting(piece)]
    return tuple(
        Chunk(tier, (trimmed(pieces[first]), *pieces[first + 1 : last]), top_of(pieces[first]), top_of(pieces[last]))
        for first, last in zip(rests, rests[1:])
        if last - first > 1
    )


LIBRARY = tuple(chunk for tier, stage in enumerate(OPENINGS) for chunk in chunks_of(tier, stage))


def unlit(piece: Piece) -> Piece:
    features: tuple[Feature, ...] = tuple(each for each in piece.features if not isinstance(each, Brazier))
    return Piece(piece.width, features)


def choices(number: int, landing: int) -> tuple[Chunk, ...]:
    tier = min(TOP_TIER, number // TIER_EVERY)
    return tuple(chunk for chunk in LIBRARY if tier - TIER_SPAN <= chunk.tier <= tier and chunk.top >= landing)


def chunk_count(number: int) -> int:
    return min(MAX_CHUNKS, FIRST_CHUNKS + number // CHUNK_EVERY)


def brazier_spacing(number: int) -> int:
    return min(MAX_SPACING, 1 + number // SPACING_EVERY)


def chosen_chunks(seed: int, number: int) -> tuple[Chunk, ...]:
    state = bytearray(2)
    set_word(state, 0, level_seed(seed, number))
    picked: list[Chunk] = []
    landing = 0
    for _ in range(chunk_count(number)):
        pool = choices(number, landing)
        picked.append(pool[next_random(state, 0) % len(pool)])
        landing = picked[-1].landing
    return tuple(picked)


@lru_cache(maxsize=CACHED_LEVELS)
def endless_course(seed: int, number: int) -> Course:
    pieces: list[Piece] = []
    spacing = brazier_spacing(number)
    for index, chunk in enumerate(chosen_chunks(seed, number)):
        pieces.extend(chunk.pieces if index % spacing == 0 else map(unlit, chunk.pieces))
    pieces.append(roof(FINAL_WIDTH, GROUND_TOP))
    return check_course(course(f"LEVEL {number + 1}", HINT, tuple(pieces)))

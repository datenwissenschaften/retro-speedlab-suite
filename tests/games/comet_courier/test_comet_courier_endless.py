from pathlib import Path

import pytest

from retrospeedlab.games.comet_courier import cartridge
from retrospeedlab.games.comet_courier.chunks import CHUNKS, Chunk, walkable
from retrospeedlab.games.comet_courier.codes import GAME_OVER, INTRO, PLAY, TITLE
from retrospeedlab.games.comet_courier.endless import (
    DIFFICULTY_CAP,
    GOAL_PAD,
    MARKER_ROW,
    START_PAD,
    endless_stage,
    marked,
)
from retrospeedlab.games.comet_courier.layout import (
    ENDLESS_SEED,
    HEALTH,
    LIVES,
    MODE,
    PREVIOUS_BUTTONS,
    RAM_SIZE,
    UNLOCKED,
)
from retrospeedlab.games.comet_courier.maps import Segment, StageMap
from retrospeedlab.games.comet_courier.pip import load_pip, store_pip
from retrospeedlab.games.comet_courier.stages import Stage, parsed
from retrospeedlab.games.comet_courier.tuning import (
    CLEAR_FRAMES,
    DYING_FRAMES,
    GAME_OVER_FRAMES,
    INTRO_FRAMES,
    MAX_HEALTH,
    PLAYER_HEIGHT,
    TILE,
    VIEW_HEIGHT,
)
from retrospeedlab.games.comet_courier.world import enter_stage, stage_of, update_world
from retrospeedlab.games.shared.pad import pad_bits
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.comet_courier.helpers import FULL_RUN, press

CHUNK_ROUTES = Path(__file__).parent / "chunks"
TITLE_FRAMES = 240
SELECT_EVERY = 7
ENDLESS_PLAY_FRAMES = 900
SEEDS = tuple(range(0, 0x10000, 0x1111))
LEVELS = range(DIFFICULTY_CAP * 3)
DISTINCT_SHARE = 0.95
UNMARKED = str.maketrans("*C", "..")


def powered_on(unlocked: bool) -> bytearray:
    ram = bytearray(RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def endless_run(wait: int) -> bytearray:
    ram = powered_on(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def playing(wait: int) -> bytearray:
    ram = endless_run(wait)
    press(ram, "", INTRO_FRAMES + 1)
    return ram


def frames_of(ram: bytearray, inputs: list[str]) -> list[bytes]:
    played: list[bytes] = []
    for names in inputs:
        press(ram, names, 1)
        played.append(bytes(ram))
    return played


def without_latch(frames: list[bytes]) -> list[bytes]:
    return [frame[:PREVIOUS_BUTTONS] + frame[PREVIOUS_BUTTONS + 1 :] for frame in frames]


def test_select_on_the_locked_title_changes_nothing() -> None:
    inputs = ["SELECT" if frame % SELECT_EVERY == 0 else "" for frame in range(TITLE_FRAMES)]
    pressed, untouched = frames_of(powered_on(False), inputs), frames_of(powered_on(False), [""] * TITLE_FRAMES)

    assert without_latch(pressed) == without_latch(untouched)
    assert pressed[-1] == untouched[-1]


def test_the_unlocked_campaign_differs_only_in_the_unlock_byte() -> None:
    locked, unlocked = powered_on(False), powered_on(True)
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(locked, buttons)
        cartridge.step(unlocked, buttons)
        assert [index for index in range(RAM_SIZE) if locked[index] != unlocked[index]] == [UNLOCKED]
        assert cartridge.won(bytes(locked)) == cartridge.won(bytes(unlocked))

    assert cartridge.won(bytes(unlocked))


def test_select_on_the_unlocked_title_starts_endless() -> None:
    ram = endless_run(TITLE_FRAMES)

    assert ram[MODE] == INTRO
    assert cartridge.endless(bytes(ram))
    assert not cartridge.won(bytes(ram))
    assert cartridge.level(bytes(ram)) == 0


def test_the_same_seed_and_inputs_give_the_same_run() -> None:
    inputs = ["RIGHT" if frame % 3 else "A+RIGHT" for frame in range(ENDLESS_PLAY_FRAMES)]

    assert frames_of(endless_run(TITLE_FRAMES), inputs) == frames_of(endless_run(TITLE_FRAMES), inputs)


def test_the_title_frame_seeds_a_different_run() -> None:
    first, second = endless_run(TITLE_FRAMES), endless_run(TITLE_FRAMES + 1)

    assert word(first, ENDLESS_SEED) != word(second, ENDLESS_SEED)
    assert stage_of(first).rows != stage_of(second).rows


def test_every_seed_builds_its_own_levels() -> None:
    levels = {endless_stage(seed, number).rows for seed in SEEDS for number in LEVELS}

    assert len(levels) >= DISTINCT_SHARE * len(SEEDS) * len(LEVELS)


def course(chunk: Chunk) -> Stage:
    return parsed(StageMap(chunk.name, "", chunk.tier, (marked(chunk.rows, "P"),)))


@pytest.mark.parametrize("chunk", CHUNKS, ids=[chunk.name for chunk in CHUNKS])
def test_pip_crosses_every_chunk_from_a_standstill_unhurt(chunk: Chunk) -> None:
    stage = course(chunk)
    ram = bytearray(RAM_SIZE)
    ram[MODE] = PLAY
    enter_stage(ram, stage, False)
    held = 0
    for buttons in route_frames(load_route(CHUNK_ROUTES / f"{chunk.name}.route")):
        update_world(ram, stage, pad_bits(buttons), pad_bits(buttons) & ~held, 0)
        held = pad_bits(buttons)
    pip = load_pip(ram)

    assert (ram[MODE], ram[HEALTH]) == (PLAY, MAX_HEALTH)
    assert pip.grounded and pip.right >= (stage.width - 1) * TILE


def unmarked(rows: Segment) -> Segment:
    return tuple(line.translate(UNMARKED) for line in rows)


def piece_at(rows: Segment, column: int) -> Segment:
    for chunk in CHUNKS:
        piece = unmarked(chunk.rows)
        if piece == tuple(line[column : column + len(piece[0])] for line in rows):
            return piece
    raise AssertionError(f"Column {column} does not start a chunk of the campaign")


def pieces(stage: Stage) -> list[Segment]:
    rows = unmarked(stage.rows)
    found: list[Segment] = [START_PAD]
    column = len(START_PAD[0])
    while column < stage.width - len(GOAL_PAD[0]):
        found.append(piece_at(rows, column))
        column += len(found[-1][0])
    return [*found, tuple(line[column:] for line in stage.rows)]


@pytest.mark.parametrize("seed", SEEDS)
def test_every_level_joins_crossed_chunks_on_flat_ground(seed: int) -> None:
    for number in LEVELS:
        stage = endless_stage(seed, number)
        found = pieces(stage)

        assert found[-1] == GOAL_PAD
        assert stage.start == (1, MARKER_ROW) and stage.checkpoint is not None and stage.goal is not None
        assert stage.boss is None
        assert all(walkable(left, -1) and walkable(right, 0) for left, right in zip(found, found[1:], strict=False))


def teleported(ram: bytearray, left: int, top: int) -> None:
    pip = load_pip(ram)
    pip.place(left, top)
    store_pip(ram, pip)


def test_clearing_a_level_counts_it_and_starts_the_next() -> None:
    ram = playing(TITLE_FRAMES)
    seed = word(ram, ENDLESS_SEED)
    goal = stage_of(ram).goal
    assert goal is not None
    column, row = goal
    teleported(ram, column * TILE, (row + 1) * TILE - PLAYER_HEIGHT)
    press(ram, "", CLEAR_FRAMES + INTRO_FRAMES + 2)

    assert (ram[MODE], cartridge.level(bytes(ram)), cartridge.won(bytes(ram))) == (PLAY, 1, False)
    assert stage_of(ram) == endless_stage(seed, 1)
    assert load_pip(ram).left < len(START_PAD[0]) * TILE


def test_the_endless_game_over_waits_for_start_and_keeps_the_unlock() -> None:
    ram = playing(TITLE_FRAMES)
    ram[LIVES] = 0
    teleported(ram, 0, VIEW_HEIGHT)
    press(ram, "", DYING_FRAMES + GAME_OVER_FRAMES + 2)

    assert ram[MODE] == GAME_OVER and cartridge.endless(bytes(ram))
    press(ram, "START", 1)
    assert (ram[MODE], ram[UNLOCKED], cartridge.endless(bytes(ram))) == (TITLE, 1, False)


def test_leaving_the_win_screen_unlocks_endless() -> None:
    ram = powered_on(False)
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(ram, buttons)
    press(ram, "", 1)
    assert ram[UNLOCKED] == 0
    press(ram, "START", 1)

    assert (ram[MODE], ram[UNLOCKED]) == (TITLE, 1)

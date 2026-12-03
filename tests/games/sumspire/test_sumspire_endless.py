from collections.abc import Iterator

from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from retrospeedlab.games.sumspire import cartridge
from retrospeedlab.games.sumspire.codes import (
    DYING,
    ENDLESS_OVER,
    INTRO,
    LARGE,
    MEDIUM,
    PLAY,
    SITTER,
    SMALL,
    TITLE,
    WIN,
)
from retrospeedlab.games.sumspire.floors import Floor
from retrospeedlab.games.sumspire.foes import foe_bases, living, place_foe
from retrospeedlab.games.sumspire.glub import load_glub, store_glub
from retrospeedlab.games.sumspire.layout import (
    CRUMBLED,
    DOOR_OPEN,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    FOE_KIND,
    HEALTH,
    LIVES,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    UNLOCKED,
)
from retrospeedlab.games.sumspire.ramp import RAMP_CAP, crash_level
from retrospeedlab.games.sumspire.spires import endless_tower
from retrospeedlab.games.sumspire.tuning import BODY_SIZES, MAX_HEALTH, POWER_LIMIT, START_LIVES, TILE
from retrospeedlab.games.sumspire.world import begin_tower, floor_of
from tests.games.sumspire.helpers import FULL_RUN, NOTHING, full_run, press
from tests.games.sumspire.reach import solvable

SELECT_FRAME = 40
TITLE_FRAMES = 120
SEEDS = tuple(range(0x0123, 0xFFFF, 0x1357))
LEVELS = range(RAMP_CAP + 10)
SETTLE_FRAMES = 60
CLIMB_FRAMES, LAND_FRAMES = 40, 40
STOREY_STEP = 3
LAUNCH = (".", "=", ".")
PATROL = "RIGHT", "A+RIGHT", "RIGHT", "B+LEFT", "LEFT", "A+LEFT", "A", ""
PATROL_FRAMES = 900
HURDLE = POWER_LIMIT
HURDLE_COLUMN = 5


def title_ram(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def endless_started(idle_frames: int) -> bytearray:
    ram = title_ram(True)
    press(ram, "", idle_frames)
    press(ram, "SELECT", 1)
    return ram


def into_play(ram: bytearray) -> bytearray:
    while ram[MODE] != PLAY:
        cartridge.step(ram, NOTHING)
    return ram


def endless_level(seed: int, number: int) -> bytearray:
    ram = title_ram(True)
    ram[ENDLESS], ram[LIVES], ram[MODE] = 1, START_LIVES, PLAY
    set_word(ram, ENDLESS_SEED, seed)
    set_word(ram, ENDLESS_CLEARED, number)
    begin_tower(ram)
    return ram


def stand(ram: bytearray, column: int, row: int, size: int) -> None:
    for base in living(ram):
        ram[base + FOE_KIND] = 0
    glub = load_glub(ram)
    width, height = BODY_SIZES[size]
    glub.size, glub.vx, glub.vy, glub.grounded = size, 0, 0, 1
    glub.place(column * TILE + (TILE - width) // 2, (row + 1) * TILE - height)
    store_glub(ram, glub)


def standing_row(ram: bytearray) -> int:
    glub = load_glub(ram)
    return glub.bottom // TILE if glub.grounded else -1


def hopped(ram: bytearray, edge: int) -> int:
    for _ in range(LAND_FRAMES):
        if load_glub(ram).right >= edge:
            break
        press(ram, "RIGHT", 1)
    press(ram, "A+RIGHT", 1)
    for _ in range(LAND_FRAMES):
        if standing_row(ram) >= 0:
            break
        press(ram, "RIGHT", 1)
    return standing_row(ram)


def patrol_inputs() -> Iterator[tuple[bool, ...]]:
    for frame in range(PATROL_FRAMES):
        yield buttons_of(PATROL[frame // 9 % len(PATROL)])


def played(ram: bytearray) -> list[bytes]:
    frames: list[bytes] = []
    for buttons in patrol_inputs():
        cartridge.step(ram, buttons)
        frames.append(bytes(ram))
    return frames


def layout(floor: Floor) -> tuple[tuple[str, ...], tuple[tuple[int, int, int, int], ...]]:
    return floor.rows, floor.foes


def climb_levels() -> Iterator[tuple[int, int]]:
    return ((seed, number) for seed in SEEDS[:4] for number in LEVELS if not crash_level(number))


def crash_levels() -> Iterator[tuple[int, int]]:
    return ((seed, number) for seed in SEEDS[:4] for number in LEVELS if crash_level(number))


def without_latch(ram: bytes | bytearray) -> bytes:
    return bytes(ram[:PREVIOUS_BUTTONS]) + bytes(ram[PREVIOUS_BUTTONS + 1 :])


def test_select_on_a_locked_title_changes_nothing() -> None:
    pressed, idle = title_ram(False), title_ram(False)
    for frame in range(TITLE_FRAMES):
        press(pressed, "SELECT" if frame % 3 else "", 1)
        press(idle, "", 1)
        assert without_latch(pressed) == without_latch(idle)
    press(pressed, "", 1)
    press(idle, "", 1)
    assert pressed == idle and pressed[MODE] == TITLE and not cartridge.endless(bytes(pressed))


def test_an_unlocked_campaign_plays_the_same_frames_as_a_locked_one() -> None:
    ram = title_ram(True)
    locked_win = unlocked_win = None
    for frame, (buttons, locked) in enumerate(zip(route_frames(load_route(FULL_RUN)), full_run())):
        cartridge.step(ram, buttons)
        assert ram[UNLOCKED] == 1 and locked[UNLOCKED] == 0
        assert ram[:UNLOCKED] == locked[:UNLOCKED] and ram[UNLOCKED + 1 :] == locked[UNLOCKED + 1 :]
        locked_win = frame if locked_win is None and cartridge.won(locked) else locked_win
        unlocked_win = frame if unlocked_win is None and cartridge.won(bytes(ram)) else unlocked_win
    assert locked_win is not None and unlocked_win == locked_win


def test_winning_the_campaign_unlocks_endless_on_the_title() -> None:
    ram = bytearray(full_run()[-1])
    assert ram[MODE] == WIN and not ram[UNLOCKED]
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED]
    press(ram, "", 1)
    press(ram, "SELECT", 1)
    assert ram[MODE] == INTRO and cartridge.endless(bytes(ram))


def test_select_on_an_unlocked_title_starts_endless() -> None:
    ram = endless_started(SELECT_FRAME)
    state = bytes(ram)
    assert cartridge.endless(state) and not cartridge.won(state) and cartridge.level(state) == 0
    assert ram[MODE] == INTRO
    into_play(ram)
    assert floor_of(ram) == endless_tower(word(ram, ENDLESS_SEED), 0).floors[0]

    campaign = title_ram(True)
    press(campaign, "START", 1)
    assert campaign[MODE] == INTRO and not cartridge.endless(bytes(campaign))


def test_endless_runs_are_deterministic_and_seeded_by_the_title() -> None:
    first, second = played(endless_started(SELECT_FRAME)), played(endless_started(SELECT_FRAME))
    assert first == second
    assert not any(cartridge.won(ram) for ram in first)

    seeds = word(endless_started(SELECT_FRAME), ENDLESS_SEED), word(endless_started(SELECT_FRAME + 1), ENDLESS_SEED)
    assert seeds[0] != seeds[1]
    for number in range(RAMP_CAP):
        assert layout(endless_tower(seeds[0], number).floors[0]) != layout(endless_tower(seeds[1], number).floors[0])


def test_every_generated_level_is_solvable() -> None:
    for seed in SEEDS:
        for number in LEVELS:
            tower = endless_tower(seed, number)
            assert solvable(tower), tower.floors[0].label
            ram = endless_level(seed, number)
            press(ram, "", SETTLE_FRAMES)
            assert (ram[MODE], ram[HEALTH]) == (PLAY, MAX_HEALTH), tower.floors[0].label


def test_small_and_medium_glub_climb_one_storey_with_a_jump() -> None:
    for seed, number in climb_levels():
        floor = endless_tower(seed, number).floors[0]
        for row in (11, 8):
            column = next(
                c
                for c in range(1, 15)
                if (floor.rows[row][c], floor.rows[row - 2][c], floor.rows[row - 3][c]) == LAUNCH
            )
            for size in (SMALL, MEDIUM):
                ram = endless_level(seed, number)
                stand(ram, column, row, size)
                press(ram, "A", CLIMB_FRAMES)
                press(ram, "", LAND_FRAMES)
                assert standing_row(ram) == row - STOREY_STEP, floor.label


def test_glub_hops_a_two_tile_gap_and_a_bigger_sitter() -> None:
    for seed, number in climb_levels():
        floor = endless_tower(seed, number).floors[0]
        line, walkway = floor.rows[9], floor.rows[8]
        gap = next(c for c in range(4, 13) if line[c - 3 : c] == "===" and line[c : c + 3] == "..=")
        for size in (SMALL, MEDIUM):
            if "^" not in walkway[gap - 3 : gap + 4]:
                ram = endless_level(seed, number)
                stand(ram, gap - 3, 8, size)
                assert hopped(ram, gap * TILE - 1) == 8 and load_glub(ram).right >= (gap + 2) * TILE, floor.label
            if "^" not in floor.rows[11][1 : HURDLE_COLUMN + 4]:
                ram = endless_level(seed, number)
                stand(ram, 1, 11, size)
                place_foe(ram, foe_bases()[0], SITTER, HURDLE_COLUMN * TILE, 11 * TILE, HURDLE)
                assert hopped(ram, HURDLE_COLUMN * TILE - TILE // 2) == 11, floor.label
                assert ram[HEALTH] == MAX_HEALTH and load_glub(ram).left > (HURDLE_COLUMN + 1) * TILE, floor.label


def test_large_glub_crashes_through_each_patch() -> None:
    for seed, number in crash_levels():
        floor = endless_tower(seed, number).floors[0]
        ram = endless_level(seed, number)
        for row in (2, 5, 8):
            patch = [column for column in range(1, 15) if floor.rows[row + 1][column] == "x"]
            stand(ram, patch[1], row, LARGE)
            press(ram, "A", 1)
            press(ram, "", LAND_FRAMES)
            assert standing_row(ram) == row + STOREY_STEP and any(ram[CRUMBLED : CRUMBLED + 2]), floor.label


def test_clearing_an_endless_level_starts_the_next_one() -> None:
    ram = into_play(endless_started(SELECT_FRAME))
    seed, floor = word(ram, ENDLESS_SEED), floor_of(ram)
    if floor.door is None:
        raise ValueError("An endless level always has a door")
    ram[DOOR_OPEN] = 1
    stand(ram, floor.door[0], floor.door[1], SMALL)
    press(ram, "", 1)
    while ram[MODE] != INTRO:
        assert cartridge.level(bytes(ram)) == 0
        press(ram, "", 1)
    assert cartridge.level(bytes(ram)) == 1 and cartridge.endless(bytes(ram))
    into_play(ram)
    assert floor_of(ram) == endless_tower(seed, 1).floors[0] != floor


def test_the_last_life_ends_endless_on_its_own_screen() -> None:
    ram = endless_level(0x0BAD, 3)
    ram[LIVES], ram[HEALTH] = 0, 1
    stand(ram, HURDLE_COLUMN, 11, SMALL)
    glub = load_glub(ram)
    place_foe(ram, foe_bases()[0], SITTER, glub.right + 2, glub.bottom - 15, HURDLE)
    press(ram, "RIGHT", 6)
    assert ram[MODE] == DYING
    while ram[MODE] == DYING:
        press(ram, "", 1)
    state = bytes(ram)
    assert ram[MODE] == ENDLESS_OVER and cartridge.endless(state) and cartridge.level(state) == 3
    assert not cartridge.won(state)
    press(ram, "START", 1)
    assert ram[MODE] == ENDLESS_OVER
    while ram[MODE_TIMER]:
        press(ram, "", 1)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED] and not cartridge.endless(bytes(ram))

import re
from hashlib import sha256

from retrospeedlab.games.shared.ram import set_triple, triple, word
from retrospeedlab.games.sumspire import cartridge
from retrospeedlab.games.sumspire.codes import (
    CLASH,
    DEFEATED,
    DYING,
    HURT,
    LARGE,
    MEDIUM,
    PLAY,
    SITTER,
    SMALL,
    TITLE,
    WARDEN,
    WIN,
)
from retrospeedlab.games.sumspire.feast import power_of
from retrospeedlab.games.sumspire.floors import TOWERS
from retrospeedlab.games.sumspire.foes import foe_bases, living, place_foe
from retrospeedlab.games.sumspire.glub import load_glub, store_glub
from retrospeedlab.games.sumspire.layout import (
    DOOR_OPEN,
    FOE_KIND,
    HEALTH,
    LEVEL,
    LIVES,
    MODE,
    POWER,
    SIZE,
    SOUND_EVENTS,
    TIMER,
)
from retrospeedlab.games.sumspire.tuning import COLUMNS, MAX_HEALTH, START_LIVES, TILE
from tests.games.sumspire.helpers import FULL_RUN, full_run, on_floor, powered_on, press, replay, started

SEMANTIC_VERSION = re.compile(r"\d+\.\d+\.\d+")
FIRST_START_POWER = 3
CRUMBLE_TOWER, CRUMBLE_FLOOR = 2, 4
FALL_FRAMES = 40


def foe_beside(ram: bytearray, kind: int, value: int) -> int:
    for base in living(ram):
        ram[base + FOE_KIND] = 0
    glub = load_glub(ram)
    base = foe_bases()[0]
    place_foe(ram, base, kind, glub.right + 2, glub.bottom - 15, value)
    return base


def test_the_cartridge_follows_the_console_contract() -> None:
    assert cartridge.TITLE == "Sumspire"
    assert SEMANTIC_VERSION.fullmatch(cartridge.VERSION)
    assert cartridge.RAM_SIZE == 2048
    assert powered_on()[MODE] == TITLE


def test_start_climbs_the_first_tower_small_and_hopeful() -> None:
    ram = started()

    assert (ram[MODE], ram[LEVEL], ram[LIVES], ram[HEALTH]) == (PLAY, 0, START_LIVES, MAX_HEALTH)
    assert (power_of(ram), ram[SIZE], ram[DOOR_OPEN]) == (FIRST_START_POWER, SMALL, 0)


def test_swallowing_a_smaller_foe_adds_its_number() -> None:
    ram = started()
    base = foe_beside(ram, SITTER, 2)
    press(ram, "RIGHT", 6)

    assert not ram[base + FOE_KIND]
    assert power_of(ram) == FIRST_START_POWER + 2


def test_a_stronger_foe_hurts_and_an_equal_one_bounces_off() -> None:
    ram = started()
    foe_beside(ram, SITTER, FIRST_START_POWER + 1)
    press(ram, "RIGHT", 6)
    assert ram[HEALTH] == MAX_HEALTH - 1 and power_of(ram) == FIRST_START_POWER

    ram = started()
    foe_beside(ram, SITTER, FIRST_START_POWER)
    events = 0
    for _ in range(6):
        press(ram, "RIGHT", 1)
        events |= word(ram, SOUND_EVENTS)
    assert ram[HEALTH] == MAX_HEALTH and events & CLASH and not events & HURT


def test_swallowing_the_warden_opens_the_door() -> None:
    ram = started()
    foe_beside(ram, WARDEN, 1)
    press(ram, "RIGHT", 8)

    assert ram[DOOR_OPEN] == 1


def test_power_makes_glub_bigger_and_heavier() -> None:
    medium, large = TOWERS[0].growth
    ram = started()
    set_triple(ram, POWER, medium)
    press(ram, "", 1)
    assert ram[SIZE] == MEDIUM
    set_triple(ram, POWER, large)
    press(ram, "", 1)
    assert ram[SIZE] == LARGE


def test_a_large_glub_crashes_through_crumbling_floors() -> None:
    tower = TOWERS[CRUMBLE_TOWER]
    ram = on_floor(CRUMBLE_TOWER, CRUMBLE_FLOOR, tower.growth[1])
    glub = load_glub(ram)
    column, row = divmod(min(tower.floors[CRUMBLE_FLOOR].crumbles), COLUMNS)[::-1]
    glub.place(column * TILE, row * TILE - glub.height)
    store_glub(ram, glub)
    press(ram, "", FALL_FRAMES)

    assert ram[SIZE] == LARGE
    assert load_glub(ram).top > (row + 1) * TILE


def test_dying_restores_the_floor_and_costs_a_life() -> None:
    ram = started()
    ram[HEALTH] = 1
    foe_beside(ram, SITTER, 100)
    press(ram, "RIGHT", 6)
    assert ram[MODE] == DYING
    while ram[MODE] == DYING:
        press(ram, "", 1)

    assert (ram[MODE], ram[LIVES], ram[HEALTH]) == (PLAY, START_LIVES - 1, MAX_HEALTH)
    assert power_of(ram) == FIRST_START_POWER


def test_the_same_inputs_give_the_same_ram() -> None:
    first = sha256(b"".join(replay(FULL_RUN))).hexdigest()

    assert first == sha256(b"".join(full_run())).hexdigest()


def test_a_savestate_restores_the_game_exactly() -> None:
    ram = started()
    press(ram, "RIGHT+A", 30)
    savestate = bytes(ram)
    press(ram, "RIGHT+B", 60)
    restored = bytearray(savestate)
    press(restored, "RIGHT+B", 60)

    assert restored == ram


def test_the_scripted_run_climbs_every_tower_and_swallows_the_king() -> None:
    frames = full_run()
    final = frames[-1]

    assert {ram[LEVEL] for ram in frames} == set(range(len(TOWERS)))
    assert final[MODE] in (DEFEATED, WIN)
    assert final[LIVES] == START_LIVES
    assert triple(final, TIMER) > 0

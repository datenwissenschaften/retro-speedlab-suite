import re
from hashlib import sha256

from retrospeedlab.games.comet_courier import cartridge
from retrospeedlab.games.comet_courier.codes import CLEAR, DEFEATED, DYING, INTRO, PLAY, TITLE, WIN
from retrospeedlab.games.comet_courier.layout import HEALTH, LEVEL, LIVES, MODE, TIMER
from retrospeedlab.games.comet_courier.pip import load_pip
from retrospeedlab.games.comet_courier.stages import BOSS_LEVEL, STAGES
from retrospeedlab.games.comet_courier.tuning import INTRO_FRAMES, MAX_HEALTH, START_LIVES
from retrospeedlab.games.shared.ram import triple
from tests.games.comet_courier.helpers import FULL_RUN, NOTHING, STAGE_ONE_RUN, powered_on, press, replay

SEMANTIC_VERSION = re.compile(r"\d+\.\d+\.\d+")
DEATH_SEARCH_FRAMES = 3000
HOP_EVERY = 40
HOP_FRAMES = 4


def started() -> bytearray:
    ram = powered_on()
    press(ram, "START", 1)
    press(ram, "", INTRO_FRAMES + 1)
    return ram


def test_the_cartridge_follows_the_console_contract() -> None:
    assert cartridge.TITLE == "Pip Express"
    assert SEMANTIC_VERSION.fullmatch(cartridge.VERSION)
    assert cartridge.RAM_SIZE == 2048
    assert powered_on()[MODE] == TITLE


def test_start_begins_stage_one_with_full_lives() -> None:
    ram = started()

    assert (ram[MODE], ram[LEVEL], ram[LIVES], ram[HEALTH]) == (PLAY, 0, START_LIVES, MAX_HEALTH)


def test_the_same_inputs_give_the_same_ram() -> None:
    first = sha256(b"".join(replay(FULL_RUN))).hexdigest()
    second = sha256(b"".join(replay(FULL_RUN))).hexdigest()

    assert first == second


def test_a_savestate_restores_the_game_exactly() -> None:
    ram = started()
    press(ram, "RIGHT+A", 40)
    savestate = bytes(ram)
    press(ram, "RIGHT+B", 90)
    restored = bytearray(savestate)
    press(restored, "RIGHT+B", 90)

    assert restored == ram


def test_the_scripted_run_clears_stage_one() -> None:
    modes = [(ram[LEVEL], ram[MODE]) for ram in replay(STAGE_ONE_RUN)]

    assert (0, CLEAR) in modes
    assert (1, INTRO) in modes


def test_the_scripted_run_beats_every_stage_and_the_boss() -> None:
    final = b""
    seen: set[int] = set()
    for ram in replay(FULL_RUN):
        seen.add(ram[LEVEL])
        final = ram

    assert seen == set(range(len(STAGES)))
    assert final[LEVEL] == BOSS_LEVEL
    assert final[MODE] in (DEFEATED, WIN)
    assert triple(final, TIMER) > 0


def run_until_hurt_badly(ram: bytearray) -> None:
    for frame in range(DEATH_SEARCH_FRAMES):
        if ram[MODE] != PLAY:
            return
        press(ram, "RIGHT+A" if frame % HOP_EVERY < HOP_FRAMES else "RIGHT", 1)


def test_dying_costs_a_life_and_respawns_at_the_start() -> None:
    ram = started()
    run_until_hurt_badly(ram)
    assert ram[MODE] == DYING
    while ram[MODE] == DYING:
        cartridge.step(ram, NOTHING)

    assert (ram[MODE], ram[LIVES], ram[HEALTH]) == (PLAY, START_LIVES - 1, MAX_HEALTH)
    assert load_pip(ram).left < STAGES[0].start[0] * 16 + 16

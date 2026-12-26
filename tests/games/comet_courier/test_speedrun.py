from retrospeedlab.games.comet_courier.codes import CLEAR, DYING, PLAY
from retrospeedlab.games.comet_courier.layout import FURTHEST_X, HEALTH, LEVEL, MODE
from retrospeedlab.games.speedrun.comet_courier import (
    ACTION_TABLE,
    STAGE_CLASSES,
    CourierMenu,
    CourierRam,
    RooftopRun,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from tests.games.comet_courier.helpers import powered_on, press, skip_story

NINE_BUTTONS = 9


def courier_ram(ram: bytes | bytearray) -> CourierRam:
    return CourierRam.from_ram(ram)


def test_the_wrapper_lists_every_stage_as_a_level() -> None:
    levels = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(levels.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert len(Wrapper.levels) == len(STAGE_CLASSES)
    assert ACTION_TABLE.shape[2] == NINE_BUTTONS


def test_one_action_presses_start() -> None:
    start_slot = 3

    assert ACTION_TABLE[:, :, start_slot].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_stage_one_after_start() -> None:
    ram = powered_on()
    menu = CourierMenu()
    menu.reset(courier_ram(ram))
    assert menu.step(courier_ram(ram))[3] is None
    press(ram, "START", 1)
    assert menu.step(courier_ram(ram))[3] is None
    press(ram, "A", 1)

    assert menu.step(courier_ram(ram))[3] is RooftopRun


def test_a_stage_rewards_progress_ends_on_death_and_hands_over_on_clear() -> None:
    ram = powered_on()
    skip_story(ram)
    press(ram, "", 100)
    stage = RooftopRun()
    stage.reset(courier_ram(ram))
    press(ram, "RIGHT", 30)
    reward, terminated, _, following = stage.step(courier_ram(ram))
    assert reward > 0 and not terminated and following is None

    ram[MODE] = DYING
    assert stage.step(courier_ram(ram))[1]

    ram[MODE], ram[LEVEL] = CLEAR, 1
    assert stage.step(courier_ram(ram))[3] is STAGE_CLASSES[1]


def test_the_ram_reports_position_lives_and_level() -> None:
    ram = powered_on()
    skip_story(ram)
    press(ram, "", 100)
    info = courier_ram(ram)

    assert info.mode == PLAY and info.health == ram[HEALTH]
    assert info.position() is not None and info.remaining_lives() == 3 and info.level() == 0
    assert info.progress() == ram[FURTHEST_X] | ram[FURTHEST_X + 1] << 8
    assert len(info.dynamics()) == 4

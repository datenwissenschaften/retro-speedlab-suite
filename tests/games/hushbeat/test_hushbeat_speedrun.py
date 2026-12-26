from retrospeedlab.games.hushbeat.codes import CAUGHT, CLEAR
from retrospeedlab.games.hushbeat.layout import HEIST, MODE
from retrospeedlab.games.speedrun.hushbeat import (
    ACTION_TABLE,
    STAGE_CLASSES,
    HushbeatMenu,
    HushbeatRam,
    PawnshopRow,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.ram import viewed
from tests.games.hushbeat.helpers import entered, on_beat, playing, powered_on, press

NINE_BUTTONS = 9
HEIST_NAMES = [
    "Pawnshop Row",
    "Velvet Gallery",
    "Clockwork Bank",
    "Opera Cellars",
    "Glasshouse Manor",
    "Maestro's Spire",
]


def info(ram: bytes | bytearray) -> HushbeatRam:
    return HushbeatRam.from_ram(ram)


def test_the_wrapper_maps_every_heist_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == HEIST_NAMES
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape[2] == NINE_BUTTONS


def test_the_menu_hands_over_to_the_first_heist() -> None:
    ram = powered_on()
    menu = HushbeatMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)
    assert menu.step(info(ram))[3] is None
    press(ram, "A", 1)

    assert menu.step(info(ram))[3] is PawnshopRow


def test_a_stage_ends_on_a_bust_and_hands_over_on_a_cracked_heist() -> None:
    ram = playing()
    stage = PawnshopRow()
    stage.reset(info(ram))
    ram[MODE] = CAUGHT
    assert stage.step(info(ram))[1]

    ram[MODE], ram[HEIST] = CLEAR, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_as_juno_closes_in_on_the_prize() -> None:
    ram = entered(0, 0)
    before = info(ram).progress()
    on_beat(ram, "DOWN")

    assert info(ram).progress() > before


def test_the_ram_reports_position_level_and_story_values() -> None:
    reading = info(playing())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0
    shown = viewed(HushbeatRam.shown_fields(), dict(reading.describe()))
    assert shown == {"Heist": 1, "Room": 1, "Loot in room": 0, "Haul": 0, "Busts": 0, "BPM": 100}
    assert len(reading.dynamics()) == 4

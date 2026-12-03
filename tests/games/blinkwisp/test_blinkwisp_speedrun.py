from retrospeedlab.games.blinkwisp.grid import ROOMS
from retrospeedlab.games.blinkwisp.layout import AREA, LIT, MODE, RAM_SIZE, ROOM, ROOMS_SEEN
from retrospeedlab.games.speedrun.blinkwisp import (
    ACTION_TABLE,
    FEAT_PROGRESS,
    ROOMS_PER_AREA,
    BlinkwispRam,
    LamplitHall,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from tests.games.blinkwisp.runs import lamplit_hall, started

TABLE_DIMENSIONS = 3


def test_the_wrapper_maps_every_area_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)
    assert list(mapped) == [
        "Lamplit Hall",
        "Mirror Gallery",
        "Moth Garden",
        "Timber Forge",
        "Clockwork Spire",
        "Gloam Moth",
    ]


def test_the_action_tables_hold_whole_presses() -> None:
    assert ACTION_TABLE.ndim == TABLE_DIMENSIONS


def test_progress_grows_until_the_area_is_cleared() -> None:
    pilot = started()
    before = BlinkwispRam.from_ram(pilot.ram)
    lamplit_hall(pilot)
    after = BlinkwispRam.from_ram(pilot.ram)
    assert before.playing() and not before.failed()
    assert after.progress() > before.progress()
    assert after.position() is not None
    pilot.playing()
    assert BlinkwispRam.from_ram(pilot.ram).level() == 1


def test_a_room_past_the_last_room_of_its_area_burns_nothing_and_still_scores() -> None:
    ram = bytearray(RAM_SIZE)
    ram[MODE], ram[AREA], ram[ROOM] = started().ram[MODE], 0, len(ROOMS[0])

    assert BlinkwispRam.from_ram(ram).burned() == 0
    assert BlinkwispRam.from_ram(ram).progress() >= 0


def test_every_area_fits_the_rooms_seen_byte() -> None:
    assert all(len(rooms) <= ROOMS_PER_AREA for rooms in ROOMS)


def test_relighting_braziers_after_walking_back_into_a_room_pays_nothing() -> None:
    ram = bytearray(RAM_SIZE)
    ram[ROOMS_SEEN], ram[LIT] = 1, 0b1
    stage = LamplitHall()
    stage.reset(BlinkwispRam.from_ram(ram))
    ram[LIT] = 0
    assert stage.step(BlinkwispRam.from_ram(ram))[0] == 0
    ram[LIT] = 0b1
    assert stage.step(BlinkwispRam.from_ram(ram))[0] == 0
    ram[LIT] = 0b11
    assert stage.step(BlinkwispRam.from_ram(ram))[0] == FEAT_PROGRESS

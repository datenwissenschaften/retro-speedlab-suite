from collections.abc import Iterator

from retrospeedlab.games.counterfall import cartridge
from retrospeedlab.games.counterfall.codes import DYING, INTRO, OVER, PLAY, TITLE
from retrospeedlab.games.counterfall.endless_flow import LIVES_START
from retrospeedlab.games.counterfall.endless_rooms import area_of, endless_level
from retrospeedlab.games.counterfall.endless_sections import DIFFICULTY_CAP
from retrospeedlab.games.counterfall.hazards import kill
from retrospeedlab.games.counterfall.layout import (
    AREA,
    ENDLESS_CLEARED,
    ENDLESS_LIVES,
    ENDLESS_SEED,
    MODE,
    PREVIOUS_BUTTONS,
    ROOM,
    UNLOCKED,
)
from retrospeedlab.games.counterfall.tuning import COLUMNS, WIN_RETURN_FRAMES
from retrospeedlab.games.counterfall.world_map import current_room
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.counterfall.endless_bot import clear_level, rest_zones, stretch_lanes
from tests.games.counterfall.helpers import FULL_RUN, press

SEEDS = (0x0001, 0x2B7E, 0x5A17, 0x9C3D, 0xC0F7, 0xE4A9)
LEVELS = range(0, DIFFICULTY_CAP + 9)
SURVEYED_SEEDS = range(0x100, 0x100 + 24)
SURVEYED_LEVELS = range(0, 2 * DIFFICULTY_CAP)
TITLE_FRAMES = 40
PLAY_LIMIT = 400


def powered_on(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def until_play(ram: bytearray) -> bytearray:
    for _ in range(PLAY_LIMIT):
        if ram[MODE] == PLAY:
            return ram
        press(ram, "", 1)
    raise AssertionError("The endless level never started")


def endless_at(seed: int, number: int) -> bytearray:
    ram = powered_on(True)
    press(ram, "SELECT", 1)
    set_word(ram, ENDLESS_SEED, seed)
    set_word(ram, ENDLESS_CLEARED, number)
    ram[AREA] = area_of(number)
    return until_play(ram)


def played(unlocked: bool, script: list[str]) -> Iterator[bytes]:
    ram = powered_on(unlocked)
    for names in script:
        cartridge.step(ram, buttons_of(names))
        yield bytes(ram)


def without(ram: bytes | bytearray, address: int) -> bytes:
    return bytes(ram[:address] + ram[address + 1 :])


def test_select_on_the_locked_title_changes_nothing() -> None:
    tail = ["", "START"] + [""] * 200
    plain = list(played(False, [""] * TITLE_FRAMES + tail))
    pressed = list(played(False, ["SELECT", "", "SELECT+LEFT", "SELECT"] * (TITLE_FRAMES // 4) + tail))

    assert [without(ram, PREVIOUS_BUTTONS) for ram in plain] == [without(ram, PREVIOUS_BUTTONS) for ram in pressed]
    assert plain[TITLE_FRAMES:] == pressed[TITLE_FRAMES:]


def test_the_unlocked_campaign_wins_on_the_same_frame() -> None:
    locked, unlocked = powered_on(False), powered_on(True)
    won_at: list[int | None] = [None, None]
    for frame, buttons in enumerate(route_frames(load_route(FULL_RUN)), 1):
        for index, ram in enumerate((locked, unlocked)):
            cartridge.step(ram, buttons)
            if won_at[index] is None and cartridge.won(bytes(ram)):
                won_at[index] = frame
        assert without(locked, UNLOCKED) == without(unlocked, UNLOCKED), frame
        assert (locked[UNLOCKED], unlocked[UNLOCKED]) == (0, 1), frame

    assert won_at[0] is not None and won_at[0] == won_at[1]


def test_winning_unlocks_endless_after_the_win_screen() -> None:
    ram = powered_on(False)
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(ram, buttons)
    assert cartridge.won(bytes(ram)) and not ram[UNLOCKED]
    press(ram, "START", 1)

    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1


def test_select_on_the_unlocked_title_starts_endless() -> None:
    ram = powered_on(True)
    press(ram, "", TITLE_FRAMES)
    press(ram, "SELECT", 1)
    view = bytes(ram)

    assert cartridge.endless(view) and not cartridge.won(view) and cartridge.level(view) == 0
    assert ram[MODE] == INTRO and ram[ENDLESS_LIVES] == LIVES_START


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    script = [""] * TITLE_FRAMES + ["SELECT"] + ["RIGHT"] * 300 + ["RIGHT+A"] + ["RIGHT"] * 200

    assert list(played(True, script)) == list(played(True, script))


def test_different_seeds_give_different_levels() -> None:
    late = list(played(True, [""] * (TITLE_FRAMES + 1) + ["SELECT"]))[-1]
    early = list(played(True, [""] * TITLE_FRAMES + ["SELECT"]))[-1]
    layouts = {tuple(room.tiles for room in endless_level(seed, 0).rooms) for seed in SEEDS}

    assert word(late, ENDLESS_SEED) != word(early, ENDLESS_SEED)
    assert len(layouts) == len(SEEDS)


def test_every_surveyed_level_keeps_a_lane_open_between_rest_zones() -> None:
    for seed in SURVEYED_SEEDS:
        for number in SURVEYED_LEVELS:
            level = endless_level(seed, number)
            for room in level.rooms:
                zones = rest_zones(room, level.corridor)
                assert zones[0].first <= 1 and zones[-1].last == COLUMNS - 1, room.name
                assert all(zone.last > zone.first for zone in zones), room.name
                assert all(stretch_lanes(room, level.corridor, *pair) for pair in zip(zones, zones[1:])), room.name


def test_a_bot_clears_levels_from_the_first_to_past_the_difficulty_cap() -> None:
    for seed in SEEDS:
        for number in LEVELS:
            clear_level(endless_at(seed, number))


def test_clearing_a_level_counts_it_and_starts_the_next() -> None:
    ram = endless_at(SEEDS[0], 0)
    ram = clear_level(ram)
    ram = until_play(ram)
    view = bytes(ram)

    assert cartridge.level(view) == 1 and ram[ROOM] == 0
    assert current_room(ram) is endless_level(SEEDS[0], 1).rooms[0]
    assert ram[ENDLESS_LIVES] == LIVES_START + 1


def died(ram: bytearray) -> bytearray:
    kill(ram)
    for _ in range(PLAY_LIMIT):
        if ram[MODE] != DYING:
            return ram
        press(ram, "", 1)
    raise AssertionError("Kit never came back from dying")


def test_every_death_costs_a_life_and_the_last_one_ends_the_run() -> None:
    ram = endless_at(SEEDS[0], 0)
    for lives in range(LIVES_START - 1, 0, -1):
        assert died(ram)[MODE] == PLAY and ram[ENDLESS_LIVES] == lives
    died(ram)
    view = bytes(ram)

    assert ram[MODE] == OVER and cartridge.endless(view) and not cartridge.won(view) and cartridge.level(view) == 0
    press(ram, "START", 1)
    assert ram[MODE] == OVER
    press(ram, "", WIN_RETURN_FRAMES)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and not cartridge.endless(bytes(ram)) and ram[UNLOCKED]

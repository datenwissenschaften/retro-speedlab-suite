from retrospeedlab.games.hushbeat import cartridge
from retrospeedlab.games.hushbeat.codes import INTRO, OVER, SHIFT, TITLE, WIN
from retrospeedlab.games.hushbeat.endless_flow import OVER_HOLD_FRAMES, STRIKE_LIMIT
from retrospeedlab.games.hushbeat.endless_levels import (
    CAPPED_FROM,
    HEIST_SPAN,
    MAX_ROOMS,
    TEMPO_CAP,
    endless_level,
    hardest_heist,
)
from retrospeedlab.games.hushbeat.layout import (
    CLEARED,
    ENDLESS_SEED,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    ROOM,
    STRIKES,
    UNLOCKED,
)
from retrospeedlab.games.hushbeat.mirror import FLIPS, mirrored
from retrospeedlab.games.hushbeat.stage import current_room
from retrospeedlab.games.hushbeat.world_map import BOSS_ROOM, FINAL_HEIST, ROOMS
from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.hushbeat.endless_pilot import booted, endless_run, fly, planned, press, reckless
from tests.games.hushbeat.helpers import FULL_RUN, full_run
from tests.games.hushbeat.solver import escapes, mirrored_plan

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xBEA7, 0xC0DE, 0xFFFF)
LEVELS = range(CAPPED_FROM + 13)
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
LEVEL_LIMIT = 30000
RUN_LIMIT = 60000
SOURCES = {
    mirrored(heist, index, flips): (heist, index, flips)
    for heist, rooms in enumerate(ROOMS)
    for index in range(len(rooms))
    for flips in range(FLIPS)
    if (heist, index) != (FINAL_HEIST, BOSS_ROOM)
}


def without(ram: Memory, address: int) -> bytes:
    return bytes(ram[:address] + ram[address + 1 :])


def unlocked_full_run() -> list[bytes]:
    ram = booted(True)
    frames: list[bytes] = []
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(ram, buttons)
        frames.append(bytes(ram))
    return frames


def first_won(frames: list[bytes] | tuple[bytes, ...]) -> int:
    return next(index for index, ram in enumerate(frames) if cartridge.won(bytes(ram)))


def test_select_on_the_locked_title_changes_nothing() -> None:
    pressed, idle = booted(False), booted(False)
    press(pressed, "", TITLE_WAIT)
    press(idle, "", TITLE_WAIT)
    press(pressed, "SELECT", 1)
    press(idle, "", 1)

    assert without(pressed, PREVIOUS_BUTTONS) == without(idle, PREVIOUS_BUTTONS)
    for _ in range(WATCHED_FRAMES):
        press(pressed, "", 1)
        press(idle, "", 1)
        assert pressed == idle
    assert pressed[MODE] == TITLE and not cartridge.endless(bytes(pressed))


def test_the_full_route_wins_on_the_same_frame_when_unlocked() -> None:
    locked, unlocked = full_run(), unlocked_full_run()

    assert len(locked) == len(unlocked)
    assert first_won(locked) == first_won(unlocked)
    for before, after in zip(locked, unlocked):
        assert without(before, UNLOCKED) == without(after, UNLOCKED)
        assert after[UNLOCKED] == 1


def test_the_win_unlocks_endless_only_when_leaving_the_win_screen() -> None:
    frames = full_run()
    ram = bytearray(frames[-1])

    assert all(not frame[UNLOCKED] for frame in frames)
    assert ram[MODE] == WIN
    press(ram, "", ram[MODE_TIMER])
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1


def test_select_on_the_unlocked_title_starts_endless() -> None:
    ram = endless_run(TITLE_WAIT)

    assert cartridge.endless(bytes(ram)) and not cartridge.won(bytes(ram))
    assert cartridge.level(bytes(ram)) == 0 and ram[MODE] == INTRO and ram[STRIKES] == 0


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram))


def recorded(ram: bytearray, presses: list[str]) -> list[bytes]:
    frames: list[bytes] = []
    for names in presses:
        press(ram, names, 1)
        frames.append(bytes(ram))
    return frames


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    ram = endless_run(TITLE_WAIT)
    presses = fly(ram, planned, lambda now: cartridge.level(bytes(now)) == 1, LEVEL_LIMIT)
    first, second = recorded(endless_run(TITLE_WAIT), presses), recorded(endless_run(TITLE_WAIT), presses)

    assert first == second
    assert first[-1] == bytes(ram)


def test_different_seeds_give_different_levels() -> None:
    seeds = {word(endless_run(wait), ENDLESS_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + 10)}
    layouts = {endless_level(seed, number).rooms for seed in seeds for number in (0, CAPPED_FROM)}

    assert len(seeds) == 10
    assert len(layouts) >= 15


def test_every_generated_level_is_fair_and_escapable() -> None:
    checked = 0
    for seed in SEEDS:
        for number in LEVELS:
            level = endless_level(seed, number)
            top = hardest_heist(number)
            assert 2 <= len(level.rooms) <= MAX_ROOMS and level.tempo <= TEMPO_CAP
            assert len(set(level.rooms)) == len(level.rooms)
            for heist, room in zip(level.heists, level.rooms, strict=True):
                assert top - HEIST_SPAN < heist <= top
                assert escapes(room, mirrored_plan(*SOURCES[room]))
            checked += 1

    assert checked >= 300


def test_the_ramp_reaches_its_cap() -> None:
    easy, hard = endless_level(SEEDS[0], 0), endless_level(SEEDS[0], CAPPED_FROM)

    assert (len(easy.rooms), easy.tempo) == (2, 0)
    assert (len(hard.rooms), hard.tempo) == (MAX_ROOMS, TEMPO_CAP)
    assert all(heist == FINAL_HEIST or heist >= FINAL_HEIST - HEIST_SPAN + 1 for heist in hard.heists)
    assert endless_level(SEEDS[0], CAPPED_FROM + 40).tempo == TEMPO_CAP


def test_clearing_a_level_starts_the_next_one() -> None:
    ram = endless_run(TITLE_WAIT)
    seed = word(ram, ENDLESS_SEED)
    fly(ram, planned, lambda now: cartridge.level(bytes(now)) == 1, LEVEL_LIMIT)

    assert ram[MODE] == INTRO and ram[STRIKES] == 0 and cartridge.endless(bytes(ram))
    fly(ram, planned, lambda now: now[MODE] == SHIFT, LEVEL_LIMIT)
    assert ram[ROOM] == 0 and current_room(ram) is endless_level(seed, 1).rooms[0]
    assert cartridge.level(bytes(ram)) == 1 and not cartridge.won(bytes(ram))


def test_three_busts_end_the_run_and_start_returns_to_the_title() -> None:
    ram = endless_run(TITLE_WAIT)
    fly(ram, reckless, lambda now: now[MODE] == OVER, RUN_LIMIT)

    assert ram[STRIKES] == STRIKE_LIMIT
    over = bytes(ram)
    assert cartridge.endless(over) and not cartridge.won(over) and cartridge.level(over) == word(ram, CLEARED)
    press(ram, "START", 1)
    assert ram[MODE] == OVER
    press(ram, "", OVER_HOLD_FRAMES)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))

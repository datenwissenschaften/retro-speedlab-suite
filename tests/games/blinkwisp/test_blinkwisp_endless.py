from retrospeedlab.games.blinkwisp import cartridge
from retrospeedlab.games.blinkwisp.chambers import DIFFICULTY_CAP, chamber
from retrospeedlab.games.blinkwisp.codes import INTRO, OVER, PLAY, TITLE
from retrospeedlab.games.blinkwisp.grid import current_room
from retrospeedlab.games.blinkwisp.harm import fall
from retrospeedlab.games.blinkwisp.layout import ENDLESS_SEED, MODE, PREVIOUS_BUTTONS, UNLOCKED
from retrospeedlab.games.blinkwisp.tuning import ENDLESS_LIVES, OVER_RETURN_FRAMES, WIN_RETURN_FRAMES
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.blinkwisp.explorer import Explorer
from tests.games.blinkwisp.pilot import Pilot
from tests.games.blinkwisp.runs import FULL_RUN

TITLE_WAIT = 30
SEED_WAITS = (10, 37, 64, 99, 150, 211)
SOLVED_LEVELS = 50
COMPARED_LEVELS = 20


def title_presses(select: bool) -> list[str]:
    return [""] * TITLE_WAIT + ["SELECT" if select else "", ""] + [""] * TITLE_WAIT + ["START"] + [""] * TITLE_WAIT


def frames_of(inputs: list[tuple[bool, ...]], unlocked: bool) -> list[bytes]:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    rams: list[bytes] = []
    for buttons in inputs:
        cartridge.step(ram, buttons)
        rams.append(bytes(ram))
    return rams


def pressed(presses: list[str]) -> list[tuple[bool, ...]]:
    return [buttons_of(names) for names in presses]


def endless_pilot(wait: int) -> Pilot:
    pilot = Pilot(cartridge.reset, cartridge.step, True)
    pilot.press("", wait)
    pilot.tap("SELECT")
    return pilot


def without(ram: bytes, address: int) -> bytes:
    return ram[:address] + ram[address + 1 :]


def test_select_on_the_locked_title_changes_nothing() -> None:
    selected = frames_of(pressed(title_presses(True)), False)
    plain = frames_of(pressed(title_presses(False)), False)
    assert all(without(a, PREVIOUS_BUTTONS) == without(b, PREVIOUS_BUTTONS) for a, b in zip(selected, plain))
    assert selected[TITLE_WAIT + 1 :] == plain[TITLE_WAIT + 1 :]
    assert not cartridge.endless(selected[TITLE_WAIT])


def test_the_full_route_wins_on_the_same_frame_unlocked() -> None:
    inputs = list(route_frames(load_route(FULL_RUN)))
    locked, unlocked = frames_of(inputs, False), frames_of(inputs, True)
    assert all(without(a, UNLOCKED) == without(b, UNLOCKED) for a, b in zip(locked, unlocked))
    assert [cartridge.won(ram) for ram in locked] == [cartridge.won(ram) for ram in unlocked]
    assert any(cartridge.won(ram) for ram in unlocked)


def test_a_campaign_win_unlocks_endless() -> None:
    pilot = Pilot(cartridge.reset, cartridge.step, False)
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(pilot.ram, buttons)
    assert not pilot.ram[UNLOCKED]
    pilot.press("", WIN_RETURN_FRAMES)
    pilot.tap("START")
    assert pilot.ram[MODE] == TITLE and pilot.ram[UNLOCKED]
    pilot.tap("SELECT")
    assert cartridge.endless(bytes(pilot.ram))


def test_select_on_the_unlocked_title_starts_endless() -> None:
    pilot = endless_pilot(TITLE_WAIT)
    ram = bytes(pilot.ram)
    assert cartridge.endless(ram) and not cartridge.won(ram) and cartridge.level(ram) == 0
    pilot.playing()
    assert current_room(pilot.ram) == chamber(word(pilot.ram, ENDLESS_SEED), 0).room


def test_endless_runs_are_deterministic_and_seeded() -> None:
    first = endless_pilot(SEED_WAITS[0])
    Explorer(first).clear_level()
    assert frames_of(pressed(first.presses), True)[-1] == bytes(first.ram)
    seeds = {word(endless_pilot(wait).ram, ENDLESS_SEED) for wait in SEED_WAITS}
    assert len(seeds) == len(SEED_WAITS)
    layouts = {tuple(chamber(seed, number).room.tiles for number in range(COMPARED_LEVELS)) for seed in seeds}
    assert len(layouts) == len(seeds)


def test_clearing_a_level_starts_the_next_one() -> None:
    pilot = endless_pilot(SEED_WAITS[1])
    seed = word(pilot.ram, ENDLESS_SEED)
    Explorer(pilot).clear_level()
    assert cartridge.level(bytes(pilot.ram)) == 1 and pilot.ram[MODE] == INTRO
    pilot.playing()
    assert current_room(pilot.ram) == chamber(seed, 1).room


def test_endless_ends_after_the_last_life() -> None:
    pilot = endless_pilot(SEED_WAITS[2])
    for _ in range(ENDLESS_LIVES):
        pilot.playing()
        fall(pilot.ram)
    pilot.wait_until(lambda ram: ram[MODE] == OVER, OVER_RETURN_FRAMES)
    assert cartridge.endless(bytes(pilot.ram)) and cartridge.level(bytes(pilot.ram)) == 0
    pilot.press("", OVER_RETURN_FRAMES)
    pilot.tap("START")
    assert pilot.ram[MODE] == TITLE and pilot.ram[UNLOCKED] and not cartridge.endless(bytes(pilot.ram))


def test_the_explorer_clears_every_generated_level() -> None:
    assert SOLVED_LEVELS > DIFFICULTY_CAP
    for wait in SEED_WAITS:
        pilot = endless_pilot(wait)
        explorer = Explorer(pilot)
        for number in range(SOLVED_LEVELS):
            assert cartridge.level(bytes(pilot.ram)) == number
            explorer.clear_level()
            assert not cartridge.won(bytes(pilot.ram)) and pilot.ram[MODE] != PLAY
        assert cartridge.endless(bytes(pilot.ram))

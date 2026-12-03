import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.duskstep import cartridge
from retrospeedlab.games.duskstep.campaign import CAMPAIGN, FINALE_ROUTE
from retrospeedlab.games.duskstep.codes import CLEAR, DROP, FINALE, INTRO, LOST, PLAY
from retrospeedlab.games.duskstep.collide import solid_box, spiked
from retrospeedlab.games.duskstep.fox import fox_px, fox_py, layer
from retrospeedlab.games.duskstep.layout import ENDLESS, MODE, ROUTE, STUMBLES
from retrospeedlab.games.duskstep.stage import route_end
from retrospeedlab.games.duskstep.tuning import BASE_SPEED, COMBO_STEP, MOST_COMBO, RAIL_BOOST, SUBPIXELS
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.speedrun.duskstep import (
    ACTION_TABLE,
    ACTIONS,
    FRAMES_PER_DECISION,
    STAGE_CLASSES,
    DuskstepMenu,
    DuskstepRam,
    MarketLane,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.environment.wrapper import lost_life
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.duskstep.helpers import full_run, playing, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
ROUTE_NAMES = ["Market Lane", "Chimney Row", "Clockmakers Stair", "Canal Ward", "Harbor Wall", "Rooftop Chase"]
NOISE_SAMPLES = 600
NOISE_SEED = 24
NOISE_MODES = (INTRO, PLAY, CLEAR, LOST, DROP)
SHORTEST_RUN = (4 * 60 + 30) * 60
LONGEST_RUN = (5 * 60 + 30) * 60
FASTEST = (BASE_SPEED + MOST_COMBO * COMBO_STEP + RAIL_BOOST) // SUBPIXELS + 1


def info(ram: bytes | bytearray) -> DuskstepRam:
    return DuskstepRam.from_ram(ram)


def test_the_wrapper_maps_every_route_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == ROUTE_NAMES
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape == (len(ACTIONS), FRAMES_PER_DECISION, NINE_BUTTONS)


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_route() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    menu = DuskstepMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is MarketLane


def test_a_stage_ends_on_a_mishap_and_hands_over_on_the_next_route() -> None:
    ram = playing()
    stage = MarketLane()
    stage.reset(info(ram))
    ram[MODE] = LOST
    assert stage.step(info(ram))[1]

    ram[MODE], ram[ROUTE] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_the_clear_banner_already_counts_as_the_next_route() -> None:
    ram = playing()
    ram[ROUTE] = 2
    assert info(ram).level() == 2

    ram[MODE] = CLEAR
    assert info(ram).level() == 3

    ram[MODE], ram[ROUTE] = INTRO, 3
    assert info(ram).level() == 3


def test_progress_grows_while_she_runs_and_with_every_route() -> None:
    frames = full_run()
    running = [info(ram).progress() for ram in frames if ram[ROUTE] == 0 and ram[MODE] == PLAY]
    routes = [info(ram).progress() for ram in frames if ram[MODE] == CLEAR]

    assert running == sorted(running) and running[0] < running[-1]
    assert routes == sorted(routes) and routes[0] < routes[-1]


def test_the_ram_reports_position_level_lives_and_story_values() -> None:
    reading = info(playing())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() == 3
    shown = viewed(DuskstepRam.shown_fields(), dict(reading.describe()))
    assert shown == {"Route": 1, "Checkpoint": 0, "Lives": 3, "Pace": 0, "Midnight": 0}
    assert len(shown) <= 6 and reading.dynamics() == (0, 0)


def test_only_a_mishap_counts_as_a_lost_life() -> None:
    frames = full_run()
    lost = [
        index
        for index, (before, after) in enumerate(zip(frames, frames[1:]))
        if lost_life(info(before).remaining_lives(), info(after))
    ]
    dropped = bytearray(frames[100])
    dropped[MODE] = DROP

    assert not lost and info(dropped).failed()


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        if sample % 3 == 0:
            ram = bytearray(b"\xff" * cartridge.RAM_SIZE)
        ram[MODE] = NOISE_MODES[sample % len(NOISE_MODES)]
        ram[ROUTE] = sample % (FINALE_ROUTE + 3)
        ram[ENDLESS] = sample % 2 * noise.randrange(2)
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()
        reading.remaining_lives()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "duskstep"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO


def test_the_full_route_wins_from_power_on_in_about_five_minutes_without_a_mishap() -> None:
    frames = full_run()

    assert cartridge.won(frames[-1]) and not any(cartridge.won(ram) for ram in frames[:-1])
    assert not any(ram[MODE] in (LOST, DROP) for ram in frames)
    assert SHORTEST_RUN <= len(frames) <= LONGEST_RUN


def test_the_full_route_never_clips_into_a_wall_or_spikes_and_never_outruns_her_pace() -> None:
    frames = full_run()
    for before, after in zip(frames, frames[1:]):
        if after[MODE] != PLAY:
            continue
        band, x, y = layer(after), fox_px(after), fox_py(after)
        assert not solid_box(after, band, x, y) and not spiked(after, band, x, y)
        if before[MODE] == PLAY and before[ROUTE] == after[ROUTE]:
            assert 0 <= x - fox_px(before) <= FASTEST


def test_the_full_route_clears_every_route_at_its_postbox_and_ends_on_the_catch() -> None:
    frames = full_run()
    for before, after in zip(frames, frames[1:]):
        if before[MODE] == PLAY and after[MODE] == CLEAR:
            assert fox_px(after) >= route_end(after) and after[ROUTE] < FINALE_ROUTE
        if after[MODE] == FINALE and before[MODE] == PLAY:
            assert after[ROUTE] == FINALE_ROUTE == len(CAMPAIGN) - 1
    assert word(frames[-1], STUMBLES) < len(CAMPAIGN)

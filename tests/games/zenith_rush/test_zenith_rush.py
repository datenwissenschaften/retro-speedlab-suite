from itertools import islice
from pathlib import Path

from retrospeedlab.engine.cartridge import load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames
from retrospeedlab.games.speedrun.zenith_rush import ACTION_TABLE, Wrapper, ZenithRam
from retrospeedlab.games.zenith_rush import cartridge
from retrospeedlab.games.zenith_rush import layout as at
from retrospeedlab.games.zenith_rush.codes import DYING, FOE_FIRE, INTRO, PLAY, TITLE, WIN
from retrospeedlab.games.zenith_rush.tuning import DYING_FRAMES, SHIP_TOP, START_LIVES
from retrospeedlab.search.environment.levels import level_map

COLLECTION = GAMES_COLLECTION
ROUTE = Path(__file__).parent / "stage1.route"
FULL_RUN = RUNS / "zenith_rush" / "full.route"
IDLE_LIMIT = 4000
SAVE_AT, PLAY_ON = 900, 600
TOP_WATCH = 800


def booted() -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    return ram


def replay(frames: int) -> bytearray:
    ram = booted()
    for buttons in islice(route_frames(load_route(ROUTE)), frames):
        cartridge.step(ram, buttons)
    return ram


def started() -> bytearray:
    ram = booted()
    cartridge.step(ram, buttons_of("START"))
    while ram[at.MODE] == INTRO:
        cartridge.step(ram, buttons_of(""))
    return ram


def test_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, "retrospeedlab.games.zenith_rush.cartridge")
    assert loaded.TITLE == "Parry Swift"


def test_reset_shows_the_title() -> None:
    assert booted()[at.MODE] == TITLE


def test_runs_are_deterministic() -> None:
    assert replay(SAVE_AT + PLAY_ON) == replay(SAVE_AT + PLAY_ON)


def test_savestate_round_trip() -> None:
    frames = list(islice(route_frames(load_route(ROUTE)), SAVE_AT + PLAY_ON))
    ram = booted()
    for buttons in frames[:SAVE_AT]:
        cartridge.step(ram, buttons)
    restored = bytearray(bytes(ram))
    for buttons in frames[SAVE_AT:]:
        cartridge.step(ram, buttons)
        cartridge.step(restored, buttons)
    assert ram == restored


def test_route_clears_stage_one_without_a_death() -> None:
    ram = replay(sum(frames for _, frames in load_route(ROUTE)))
    assert ram[at.LEVEL] == 1
    assert ram[at.LIVES] == START_LIVES


def test_the_full_route_beats_the_game_from_power_on() -> None:
    ram = booted()
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(ram, buttons)
    assert ram[at.MODE] == WIN


def test_idle_ship_dies_and_respawns() -> None:
    ram = started()
    for _ in range(IDLE_LIMIT):
        cartridge.step(ram, buttons_of(""))
        if ram[at.MODE] == DYING:
            break
    assert ram[at.MODE] == DYING
    for _ in range(DYING_FRAMES):
        cartridge.step(ram, buttons_of(""))
    assert ram[at.MODE] == PLAY
    assert ram[at.LIVES] == START_LIVES - 1
    assert ram[at.SAFETY] > 0


def test_progress_grows_along_the_route() -> None:
    early = ZenithRam.from_ram(replay(SAVE_AT))
    later = ZenithRam.from_ram(replay(SAVE_AT + PLAY_ON))
    assert early.playing() and later.playing()
    assert later.progress() > early.progress()


def test_wrapper_levels_match_its_states() -> None:
    assert len(level_map(Wrapper.levels, Wrapper.state_classes)) == len(Wrapper.levels)
    assert ACTION_TABLE.shape[2] == len(buttons_of(""))


def test_foes_still_fire_at_a_ship_hugging_the_top() -> None:
    ram = started()
    shots_at_top = 0
    for _ in range(TOP_WATCH):
        cartridge.step(ram, buttons_of("B+UP"))
        at_top = ram[at.MODE] == PLAY and ram[at.SHIP_Y] == SHIP_TOP
        shots_at_top += at_top and bool(word(ram, at.SOUND_EVENTS) & FOE_FIRE)
    assert shots_at_top > 0

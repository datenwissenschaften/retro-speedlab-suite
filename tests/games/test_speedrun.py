import random
import re
from importlib import import_module
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

from retrospeedlab.arcade.console import cartridge as cartridge_of
from retrospeedlab.arcade.console import frames
from retrospeedlab.engine.cartridge import Cartridge, Sound, on_title
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name, load_collection
from retrospeedlab.engine.console import Console
from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.shared.pad import BUTTON_NAMES, buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames
from retrospeedlab.search.route.route_map import RouteMap

SLUGS = [game.slug for game in load_collection(GAMES_COLLECTION).games]
# Tiltknight drops its ball straight from the title, every other game opens with an intro.
FIRST_MODES = {slug: "INTRO" for slug in SLUGS} | {"tiltknight": "PLUNGE"}
STORIED = [slug for slug in SLUGS if (GAMES_COLLECTION / slug / "story.py").is_file()]
START_SLOT = BUTTON_NAMES.index("START")
SOUNDED_SLUGS = [slug for slug in SLUGS if isinstance(cartridge_of(slug), Sound)]
# Each of these games' speedrun test modules holds NOISE_FIELDS: the RAM addresses its readings branch on,
# with the values a run can hold there.
NOISY_SLUGS = [
    "caromfist",
    "duskstep",
    "embercairn",
    "floeporter",
    "fusehop",
    "goose_joust",
    "hailward",
    "keytooth",
    "milkhop",
    "quilt_night",
    "tiltknight",
    "windrung",
]
NOISE_SAMPLES = 600
FILLS = (0x00, 0xFF)
# Embercairn's level card shows seven colours.
BUSY_SCREEN_COLORS = {slug: 8 for slug in SLUGS} | {"embercairn": 7}
# Scarabogey's endless card shows seven colours too, before the field appears.
ENDLESS_START_COLORS = BUSY_SCREEN_COLORS | {"scarabogey": 7}
DRAW_EVERY = 45
TITLE_WAIT = 30
# A route may end early in an outro of up to 1080 frames; the win screen then holds 120, so 480 more is plenty.
WIN_SCREEN_LIMIT = 1080 + 480
IDLE = buttons_of("")
# The stream shows each goal, so a state name such as SculleryFloor must not leak into it.
GLUED_WORDS = re.compile(r"[a-z][A-Z]")


def opening_mode(slug: str) -> str:
    return "STORY" if slug in STORIED else FIRST_MODES[slug]


def speedrun(slug: str) -> ModuleType:
    return import_module(f"retrospeedlab.games.speedrun.{slug}")


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_the_wrapper_reads_the_console_ram(slug: str, tmp_path: Path) -> None:
    console = Console(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, slug), False)
    wrapper = speedrun(slug).Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    codes = import_module(f"retrospeedlab.games.{slug}.codes")
    assert wrapper.read_ram().mode == getattr(codes, opening_mode(slug))


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_one_action_presses_start(slug: str) -> None:
    assert speedrun(slug).ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_the_goals_read_as_words_not_state_names(slug: str) -> None:
    goals = [state.goal for state in speedrun(slug).Wrapper.state_classes]
    assert [goal for goal in goals if GLUED_WORDS.search(goal)] == []


@pytest.mark.parametrize("slug", NOISY_SLUGS, ids=NOISY_SLUGS)
def test_any_memory_reads_without_crashing(slug: str) -> None:
    fields = import_module(f"tests.games.{slug}.test_{slug}_speedrun").NOISE_FIELDS
    size = import_module(f"retrospeedlab.games.{slug}.cartridge").RAM_SIZE
    ram_info = speedrun(slug).Wrapper.ram_info_cls
    noise = random.Random(slug)
    for sample in range(NOISE_SAMPLES):
        fill = FILLS[sample // 3 % len(FILLS)]
        ram = bytearray([fill]) * size if sample % 3 == 0 else bytearray(noise.randbytes(size))
        for address, values in fields.items():
            ram[address] = values[sample % len(values)]
        reading = ram_info.from_ram(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()
        reading.remaining_lives()
        reading.level()
        reading.failed()


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_a_savestate_resumes_the_same_run(slug: str) -> None:
    cartridge = import_module(f"retrospeedlab.games.{slug}.cartridge")
    inputs = list(route_frames(load_route(RUNS / slug / "full.route")))
    middle = len(inputs) // 2
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    for buttons in inputs[:middle]:
        cartridge.step(ram, buttons)
    resumed = bytearray(bytes(ram))
    for buttons in inputs[middle:]:
        cartridge.step(ram, buttons)
        cartridge.step(resumed, buttons)
    assert resumed == ram


@pytest.mark.parametrize("slug", SOUNDED_SLUGS, ids=SOUNDED_SLUGS)
def test_play_sound_handles_every_frame_of_the_run(slug: str) -> None:
    cartridge = cartridge_of(slug)
    assert isinstance(cartridge, Sound)
    HEADLESS.stage(slug, cartridge)
    for ram in frames(cartridge, False, route_frames(load_route(RUNS / slug / "full.route"))):
        cartridge.play_sound(ram)


def colors_drawn(cartridge: Cartridge, ram: bytes) -> int:
    cartridge.draw(ram)
    screen = HEADLESS.screen().astype(np.uint32)
    assert screen.shape == (240, 256, 3)
    return len(np.unique(screen[..., 0] << 16 | screen[..., 1] << 8 | screen[..., 2]))


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_the_title_screen_draws_locked_and_unlocked(slug: str) -> None:
    cartridge = cartridge_of(slug)
    HEADLESS.stage(slug, cartridge)
    for unlocked in (False, True):
        ram = bytearray(cartridge.RAM_SIZE)
        cartridge.reset(ram, unlocked)
        assert colors_drawn(cartridge, bytes(ram)) >= BUSY_SCREEN_COLORS[slug], unlocked


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_select_on_the_unlocked_title_draws_a_busy_endless_start(slug: str) -> None:
    cartridge = cartridge_of(slug)
    HEADLESS.stage(slug, cartridge)
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, True)
    for _ in range(TITLE_WAIT):
        cartridge.step(ram, IDLE)
    cartridge.step(ram, buttons_of("SELECT"))

    assert cartridge.endless(bytes(ram))
    assert colors_drawn(cartridge, bytes(ram)) >= ENDLESS_START_COLORS[slug]


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_every_moment_of_the_run_draws_a_busy_screen(slug: str) -> None:
    cartridge = cartridge_of(slug)
    HEADLESS.stage(slug, cartridge)
    run = frames(cartridge, False, route_frames(load_route(RUNS / slug / "full.route")))
    for index, ram in enumerate(run):
        if index % DRAW_EVERY == 0:
            assert colors_drawn(cartridge, ram) >= BUSY_SCREEN_COLORS[slug], index


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_the_full_route_wins_from_power_on_without_a_death(slug: str) -> None:
    cartridge = cartridge_of(slug)
    run = list(frames(cartridge, False, route_frames(load_route(RUNS / slug / "full.route"))))
    won = [cartridge.won(ram) for ram in run]

    assert won[-1] and won == sorted(won)
    assert not any(cartridge.dead(ram) for ram in run)


def first_won(cartridge: Cartridge, run: list[bytes]) -> int:
    return next(index for index, ram in enumerate(run) if cartridge.won(ram))


def without(ram: bytes, address: int) -> bytes:
    return ram[:address] + ram[address + 1 :]


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_the_full_route_wins_on_the_same_frame_when_unlocked(slug: str) -> None:
    cartridge = cartridge_of(slug)
    route = load_route(RUNS / slug / "full.route")
    locked = list(frames(cartridge, False, route_frames(route)))
    unlocked = list(frames(cartridge, True, route_frames(route)))
    unlock = unlock_address(cartridge)

    assert len(locked) == len(unlocked)
    assert first_won(cartridge, locked) == first_won(cartridge, unlocked)
    for before, after in zip(locked, unlocked, strict=True):
        assert without(before, unlock) == without(after, unlock)
        assert (before[unlock], after[unlock]) == (0, 1)


def unlock_address(cartridge: Cartridge) -> int:
    locked, unlocked = bytearray(cartridge.RAM_SIZE), bytearray(cartridge.RAM_SIZE)
    cartridge.reset(locked, False)
    cartridge.reset(unlocked, True)
    return next(address for address, (off, on) in enumerate(zip(locked, unlocked)) if off != on)


def leave_the_win_screen(cartridge: Cartridge, ram: bytearray, unlock: int) -> bytes:
    for _ in range(WIN_SCREEN_LIMIT):
        left = bytearray(ram)
        cartridge.step(left, buttons_of("START"))
        if on_title(bytes(left)):
            return bytes(left)
        cartridge.step(ram, IDLE)
        assert not on_title(bytes(ram)) and not ram[unlock]
    raise AssertionError(f"START never left the win screen in {WIN_SCREEN_LIMIT} frames")


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_the_win_unlocks_endless_only_when_leaving_the_win_screen(slug: str) -> None:
    cartridge = cartridge_of(slug)
    unlock = unlock_address(cartridge)
    *_, last = frames(cartridge, False, route_frames(load_route(RUNS / slug / "full.route")))

    assert leave_the_win_screen(cartridge, bytearray(last), unlock)[unlock] == 1

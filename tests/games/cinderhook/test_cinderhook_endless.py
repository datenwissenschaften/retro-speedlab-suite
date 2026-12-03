from itertools import chain, repeat

from retrospeedlab.arcade.console import frames
from retrospeedlab.games.cinderhook import cartridge
from retrospeedlab.games.cinderhook.checkpoints import place_hero
from retrospeedlab.games.cinderhook.codes import CLEAR, INTRO, OVER, PLAY, TITLE, WIN
from retrospeedlab.games.cinderhook.courses import current_course
from retrospeedlab.games.cinderhook.endless_levels import (
    LIBRARY,
    MAX_CHUNKS,
    TIER_SPAN,
    TOP_TIER,
    brazier_spacing,
    chosen_chunks,
    chunk_count,
    endless_course,
)
from retrospeedlab.games.cinderhook.endless_run import MAX_LIVES, START_LIVES
from retrospeedlab.games.cinderhook.layout import ENDLESS_SEED, LIVES, MODE, PREVIOUS_BUTTONS, UNLOCKED
from retrospeedlab.games.cinderhook.terrain import HALF
from retrospeedlab.games.cinderhook.tuning import (
    CLEAR_FRAMES,
    DYING_FRAMES,
    FALL_LIMIT,
    INTRO_FRAMES,
    OVER_LOCK_FRAMES,
    TILE,
)
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.cinderhook.endless_bot import (
    NUMBERS,
    SEEDS,
    crossed,
    endless_level,
    junctions,
    level_set,
    load_recipes,
    pair_key,
    posed,
    recipe_for,
)
from tests.games.cinderhook.helpers import FULL_RUN, press

TITLE_WAIT = 30
PLAY_FRAMES = 120
CAP_LEVEL = 10
FAR_LEVEL = 60


def inputs(names: tuple[tuple[str, int], ...]) -> list[tuple[bool, ...]]:
    return [buttons_of(name) for name, count in names for _ in range(count)]


def endless_inputs(wait: int) -> list[tuple[bool, ...]]:
    return inputs((("", wait), ("SELECT", 1), ("", INTRO_FRAMES), ("RIGHT", PLAY_FRAMES)))


def started(unlocked: bool, wait: int) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def without_pad(ram: bytes) -> bytes:
    return ram[:PREVIOUS_BUTTONS] + ram[PREVIOUS_BUTTONS + 1 :]


def test_select_on_the_locked_title_changes_nothing_but_the_pad_latch() -> None:
    pressed = list(frames(cartridge, False, iter(endless_inputs(TITLE_WAIT))))
    idle = list(frames(cartridge, False, iter(inputs((("", len(pressed)),)))))

    assert [without_pad(ram) for ram in pressed] == [without_pad(ram) for ram in idle]
    assert pressed[-1][MODE] == TITLE


def test_the_unlocked_campaign_plays_the_same_frames() -> None:
    route = list(route_frames(load_route(FULL_RUN)))
    locked = list(frames(cartridge, False, iter(route)))
    unlocked = list(frames(cartridge, True, iter(route)))

    for old, new in zip(locked, unlocked, strict=True):
        assert old[:UNLOCKED] + old[UNLOCKED + 1 :] == new[:UNLOCKED] + new[UNLOCKED + 1 :]
        assert (old[UNLOCKED], new[UNLOCKED]) == (0, 1)
    assert [cartridge.won(ram) for ram in locked] == [cartridge.won(ram) for ram in unlocked]
    assert cartridge.won(unlocked[-1])


def test_leaving_the_win_screen_unlocks_endless() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(ram, buttons)
    while ram[MODE] != WIN:
        press(ram, "", 1)
    assert not ram[UNLOCKED]
    while ram[MODE] == WIN:
        press(ram, "START", 1)
        press(ram, "", 1)

    assert ram[MODE] == TITLE and ram[UNLOCKED]


def test_select_on_the_unlocked_title_starts_endless() -> None:
    ram = started(True, TITLE_WAIT)

    assert ram[MODE] == INTRO
    assert cartridge.endless(ram) and not cartridge.won(ram)
    assert cartridge.level(ram) == 0 and ram[LIVES] == START_LIVES
    press(ram, "", INTRO_FRAMES)
    assert ram[MODE] == PLAY and current_course(ram) == endless_course(word(ram, ENDLESS_SEED), 0)


def test_start_still_starts_the_campaign_when_unlocked() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, True)
    press(ram, "START+SELECT", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(ram)


def test_the_same_inputs_give_the_same_run() -> None:
    first = list(frames(cartridge, True, iter(endless_inputs(TITLE_WAIT))))
    second = list(frames(cartridge, True, iter(endless_inputs(TITLE_WAIT))))

    assert first == second
    assert cartridge.endless(first[-1])


def test_the_title_moment_seeds_different_levels() -> None:
    seeds = {word(started(True, wait), ENDLESS_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + 8)}
    layouts = {endless_course(seed, 0).tiles for seed in seeds}

    assert len(seeds) == 8 and len(layouts) > 1


def test_difficulty_ramps_up_to_a_cap() -> None:
    assert chunk_count(0) < chunk_count(CAP_LEVEL) == chunk_count(FAR_LEVEL) == MAX_CHUNKS
    assert brazier_spacing(0) < brazier_spacing(CAP_LEVEL) == brazier_spacing(FAR_LEVEL)
    early = {chunk.tier for seed in SEEDS for chunk in chosen_chunks(seed, 0)}
    late = {chunk.tier for seed in SEEDS for chunk in chosen_chunks(seed, FAR_LEVEL)}
    assert early == {0}
    assert late == set(range(TOP_TIER - TIER_SPAN, TOP_TIER + 1))


def test_every_generated_level_joins_its_chunks_fairly() -> None:
    for seed in SEEDS:
        for number in NUMBERS:
            chunks = chosen_chunks(seed, number)
            assert len(chunks) == chunk_count(number)
            for before, after in zip(chunks, chunks[1:]):
                assert after.top >= before.landing
            assert endless_course(seed, number).columns == junctions(seed, number)[-1].stop


def test_every_junction_of_the_level_set_is_crossed_by_the_real_rules() -> None:
    recipes = load_recipes()
    pairs = {pair_key(junction): junction for junction in reversed(level_set())}

    assert {junction.chunk for junction in pairs.values()} == set(range(len(LIBRARY)))
    for junction in pairs.values():
        assert crossed(posed(junction), junction, route_frames(recipe_for(recipes, junction))), pair_key(junction)


def test_clearing_a_level_counts_it_and_starts_the_next() -> None:
    ram = endless_level(SEEDS[1], 0)
    course = current_course(ram)
    place_hero(ram, course.goal_x + HALF, course.start[1])
    press(ram, "", 1)
    assert ram[MODE] == CLEAR and cartridge.level(ram) == 0
    press(ram, "", CLEAR_FRAMES + INTRO_FRAMES + 1)

    assert cartridge.level(ram) == 1 and ram[MODE] == PLAY
    assert ram[LIVES] == min(MAX_LIVES, START_LIVES + 1)
    assert current_course(ram) == endless_course(SEEDS[1], 1)
    assert cartridge.endless(ram) and not cartridge.won(ram)


def test_the_last_life_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = endless_level(SEEDS[2], 0)
    for _ in range(START_LIVES):
        place_hero(ram, current_course(ram).start[0], FALL_LIMIT + TILE)
        press(ram, "", DYING_FRAMES + 1)
    assert ram[MODE] == OVER and cartridge.endless(ram) and cartridge.level(ram) == 0
    press(ram, "START", 1)
    assert ram[MODE] == OVER
    for buttons in chain(repeat(buttons_of(""), OVER_LOCK_FRAMES), [buttons_of("START")]):
        cartridge.step(ram, buttons)

    assert ram[MODE] == TITLE and not cartridge.endless(ram) and ram[UNLOCKED]

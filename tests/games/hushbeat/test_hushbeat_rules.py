from retrospeedlab.games.hushbeat import cartridge
from retrospeedlab.games.hushbeat.codes import CAUGHT, PLAY, SHIFT, TITLE, WIN
from retrospeedlab.games.hushbeat.heists import HEISTS
from retrospeedlab.games.hushbeat.layout import (
    BAR_BEAT,
    BEAT_LENGTH,
    BEAT_PHASE,
    BUSTS,
    DASH_WAIT,
    HERO_CELL,
    MODE,
    PENDING_TEMPO,
    QUEUED,
    ROOM,
    ROOM_LOOT,
    TEMPO,
    TRIPPED,
)
from retrospeedlab.games.hushbeat.rules import locked_cells
from retrospeedlab.games.hushbeat.tuning import (
    BEAT_LADDER,
    CAUGHT_FRAMES,
    COLUMNS,
    DASH_COOLDOWN,
    LATE_WINDOW,
    WIN_HOLD_FRAMES,
)
from retrospeedlab.games.hushbeat.watch import spotted, watching
from retrospeedlab.games.hushbeat.world_map import ROOMS
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.hushbeat.helpers import FULL_RUN, NOTHING, entered, full_run, on_beat, press, to_beat

ALLEY_START = ROOMS[0][0].start
BESIDE_COIN = 2 * COLUMNS + 10
GUARD_LANE = 8 * COLUMNS + 6
BESIDE_PRIZE = 10 * COLUMNS + 6
BESIDE_EXIT = 10 * COLUMNS + 14
EARLY_LEAD = 3


def test_a_step_on_the_beat_moves_juno_one_tile() -> None:
    ram = entered(0, 0)
    on_beat(ram, "RIGHT")

    assert ram[HERO_CELL] == ALLEY_START + 1


def test_an_early_press_waits_for_the_beat() -> None:
    ram = entered(0, 0)
    while ram[BEAT_LENGTH] - ram[BEAT_PHASE] != EARLY_LEAD:
        cartridge.step(ram, NOTHING)
    press(ram, "RIGHT", 1)
    assert ram[QUEUED] and ram[HERO_CELL] == ALLEY_START
    to_beat(ram)
    press(ram, "", 1)

    assert ram[HERO_CELL] == ALLEY_START + 1


def test_an_off_beat_press_trips_juno_for_the_next_beat() -> None:
    ram = entered(0, 0)
    on_beat(ram, "")
    press(ram, "", LATE_WINDOW + 2)
    press(ram, "RIGHT", 1)
    assert ram[TRIPPED]
    on_beat(ram, "RIGHT")
    assert ram[HERO_CELL] == ALLEY_START
    on_beat(ram, "RIGHT")

    assert ram[HERO_CELL] == ALLEY_START + 1


def test_a_dash_leaps_two_tiles_then_needs_a_bar_to_recharge() -> None:
    ram = entered(0, 0)
    on_beat(ram, "A+RIGHT")
    assert ram[HERO_CELL] == ALLEY_START + 2 and ram[DASH_WAIT] == DASH_COOLDOWN
    on_beat(ram, "A+RIGHT")

    assert ram[HERO_CELL] == ALLEY_START + 3


def test_loot_speeds_up_the_song_from_the_next_bar() -> None:
    ram = entered(0, 0)
    ram[HERO_CELL] = BESIDE_COIN
    on_beat(ram, "RIGHT")
    assert ram[PENDING_TEMPO] == ram[TEMPO] + 1
    on_beat(ram, "")
    while ram[BAR_BEAT]:
        cartridge.step(ram, NOTHING)

    assert ram[TEMPO] == HEISTS[0].base_tempo + 1
    assert ram[BEAT_LENGTH] == BEAT_LADDER[ram[TEMPO]] < BEAT_LADDER[HEISTS[0].base_tempo]


def test_a_guard_lantern_busts_juno_and_the_room_starts_over() -> None:
    ram = entered(0, 0)
    ram[HERO_CELL] = GUARD_LANE
    on_beat(ram, "")
    press(ram, "", LATE_WINDOW)
    assert ram[MODE] == CAUGHT and word(ram, BUSTS) == 1
    press(ram, "", CAUGHT_FRAMES)

    assert ram[MODE] == SHIFT and ram[HERO_CELL] == ALLEY_START and not word(ram, ROOM_LOOT)


def test_a_bust_takes_back_the_tempo_of_the_room() -> None:
    ram = entered(0, 0)
    entry = ram[PENDING_TEMPO]
    ram[HERO_CELL] = BESIDE_COIN
    on_beat(ram, "RIGHT")
    ram[HERO_CELL] = GUARD_LANE
    on_beat(ram, "")
    press(ram, "", LATE_WINDOW + CAUGHT_FRAMES)

    assert ram[TEMPO] == ram[PENDING_TEMPO] == entry


def test_the_prize_opens_the_exit_to_the_next_room() -> None:
    ram = entered(0, 0)
    room = ROOMS[0][0]
    ram[HERO_CELL] = BESIDE_PRIZE
    on_beat(ram, "RIGHT")
    assert not locked_cells(room, word(ram, ROOM_LOOT))
    ram[HERO_CELL] = BESIDE_EXIT
    on_beat(ram, "RIGHT")

    assert ram[ROOM] == 1 and ram[MODE] == SHIFT


def test_the_locked_exit_stops_juno() -> None:
    ram = entered(0, 0)
    ram[HERO_CELL] = BESIDE_EXIT
    on_beat(ram, "RIGHT")

    assert ram[HERO_CELL] == BESIDE_EXIT and ram[MODE] == PLAY


def test_every_room_starts_out_of_sight() -> None:
    for rooms in ROOMS:
        for room in rooms:
            assert not spotted(room, watching(room, 0, 0), room.start), room.name


def test_the_full_route_beats_the_game_without_a_bust() -> None:
    last = full_run()[-1]

    assert last[MODE] == WIN and word(last, BUSTS) == 0


def test_a_savestate_resumes_the_same_run() -> None:
    inputs = list(route_frames(load_route(FULL_RUN)))
    frames = full_run()
    middle = len(inputs) // 2
    resumed = bytearray(frames[middle - 1])
    for buttons in inputs[middle:]:
        cartridge.step(resumed, buttons)

    assert bytes(resumed) == frames[-1]


def test_start_returns_to_the_title_only_after_the_win_screen_settles() -> None:
    ram = bytearray(full_run()[-1])
    press(ram, "START", 1)
    assert ram[MODE] == WIN
    press(ram, "", WIN_HOLD_FRAMES)
    press(ram, "START", 1)

    assert ram[MODE] == TITLE

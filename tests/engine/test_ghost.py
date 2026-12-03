from typing import cast

from retrospeedlab.engine.cartridge import BUTTONS, RAM_SIZE, Cartridge, load_cartridge
from retrospeedlab.engine.collection import DEMO_COLLECTION
from retrospeedlab.engine.ghost import CATCH_UP_FRAMES, OWN_NAME, Attempt, Death, Deaths, Ghost, Watch
from retrospeedlab.engine.pad import packed
from tests.engine.test_console import DEMO

RIGHT = packed(tuple(name == "RIGHT" for name in BUTTONS))
WALK = load_cartridge(DEMO_COLLECTION, DEMO)


def walked(frames: int) -> bytes:
    ram = bytearray(RAM_SIZE)
    WALK.reset(ram, False)
    for _ in range(frames):
        WALK.step(ram, tuple(name == "RIGHT" for name in BUTTONS))
    return bytes(ram)


def test_a_ghost_replays_its_inputs_in_step_with_the_player_and_catches_up_in_slices():
    ghost = Ghost(WALK, bytes([RIGHT]) * 500)
    ghost.follow(CATCH_UP_FRAMES * 2)
    assert ghost.frame == CATCH_UP_FRAMES and bytes(ghost.ram) == walked(CATCH_UP_FRAMES)
    ghost.follow(CATCH_UP_FRAMES * 2)
    assert bytes(ghost.ram) == walked(CATCH_UP_FRAMES * 2)
    ghost.follow(1)
    assert ghost.frame == 1 and bytes(ghost.ram) == walked(1)


def test_a_ghost_stays_on_its_last_frame_once_its_inputs_run_out():
    ghost = Ghost(WALK, bytes([RIGHT]) * 10)
    ghost.follow(30)
    ghost.follow(31)
    assert ghost.frame == 10 and bytes(ghost.ram) == walked(10)


class Falling:
    VERSION = "1.0.0"

    def endless(self, ram: bytes) -> bool:
        return False

    def hero(self, ram: bytes) -> tuple[int, int, int] | None:
        return None if ram[1] else (2, ram[2], 40)

    def dead(self, ram: bytes) -> bool:
        return bool(ram[1])

    def won(self, ram: bytes) -> bool:
        return False

    def level(self, ram: bytes) -> int:
        return 3


def test_the_watch_reports_one_attempt_per_death_where_the_hero_was_last_seen():
    watch = Watch("falling", cast(Cartridge, Falling()))
    playing, falling = bytes([1, 0, 70]), bytes([1, 1, 0])
    reports = [watch.attempt(ram, frame) for frame, ram in enumerate([playing, falling, falling, playing], 1)]
    assert reports == [None, Attempt("falling", "1.0.0", 3, 2, 70, 40, 2, True), None, None]
    assert watch.fallen == [Deaths(3, (Death(2, 70, 40, OWN_NAME),))]


def test_the_watch_reports_the_won_frame():
    watch = Watch(DEMO, WALK)
    reports = [watch.attempt(walked(frame), frame) for frame in range(1, 200)]
    won = [report for report in reports if report is not None]
    assert won == [Attempt(DEMO, "1.0.0", 3, 0, 202, 122, 184, False)] and watch.fallen == []

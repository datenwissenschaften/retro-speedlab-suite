from collections.abc import Callable

from retrospeedlab.games.blinkwisp.body import hero_center
from retrospeedlab.games.blinkwisp.codes import PLAY
from retrospeedlab.games.blinkwisp.layout import MODE, RAM_SIZE, WISP_COOLDOWN, WISP_FLYING, WISP_X, WISP_Y
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word

Stepper = Callable[[bytearray, tuple[bool, ...]], None]
Check = Callable[[bytearray], bool]
STUCK_FRAMES = 40
ARRIVAL = 1
EXIT_LIMIT = 300
WISP_WAIT = 200


def heading(delta: int, positive: str, negative: str) -> str:
    if delta > ARRIVAL:
        return positive
    if delta < -ARRIVAL:
        return negative
    return ""


class Pilot:
    def __init__(self, reset: Callable[[bytearray, bool], None], step: Stepper, unlocked: bool) -> None:
        self.ram = bytearray(RAM_SIZE)
        self.step = step
        self.presses: list[str] = []
        reset(self.ram, unlocked)

    def press(self, names: str, frames: int) -> None:
        for _ in range(frames):
            self.step(self.ram, buttons_of(names))
            self.presses.append(names)

    def tap(self, names: str) -> None:
        self.press(names, 1)
        self.press("", 1)

    def wait_until(self, check: Check, limit: int) -> None:
        for _ in range(limit):
            if check(self.ram):
                return
            self.press("", 1)
        raise TimeoutError(f"Waited {limit} frames in vain at {hero_center(self.ram)}")

    def playing(self) -> None:
        self.wait_until(lambda ram: ram[MODE] == PLAY, 600)

    def walk_to(self, x: int, y: int) -> None:
        still, last = 0, hero_center(self.ram)
        while True:
            hero_x, hero_y = hero_center(self.ram)
            names = "+".join(
                name for name in (heading(x - hero_x, "RIGHT", "LEFT"), heading(y - hero_y, "DOWN", "UP")) if name
            )
            if not names:
                return
            self.press(names, 1)
            still = still + 1 if hero_center(self.ram) == last else 0
            last = hero_center(self.ram)
            if still > STUCK_FRAMES or self.ram[MODE] != PLAY:
                raise RuntimeError(f"Stuck walking from {last} to {(x, y)} in mode {self.ram[MODE]}")

    def walk_off(self, direction: str) -> None:
        for _ in range(EXIT_LIMIT):
            self.press(direction, 1)
            if self.ram[MODE] != PLAY:
                return
        raise TimeoutError(f"Walked {direction} for {EXIT_LIMIT} frames without leaving the room")

    def next_room(self, direction: str) -> None:
        self.walk_off(direction)
        self.playing()

    def throw(self, direction: str) -> None:
        self.wait_until(lambda ram: not ram[WISP_FLYING] and not ram[WISP_COOLDOWN], WISP_WAIT)
        self.press(f"B+{direction}", 1)
        self.press("", 1)
        self.tap("A")

    def blink_when(self, check: Check, limit: int) -> None:
        self.wait_until(check, limit)
        self.tap("A")

    def settled(self) -> None:
        self.wait_until(lambda ram: not ram[WISP_FLYING], WISP_WAIT)


def wisp_x(ram: bytearray) -> int:
    return word(ram, WISP_X) if ram[WISP_FLYING] else -1


def wisp_y(ram: bytearray) -> int:
    return word(ram, WISP_Y) if ram[WISP_FLYING] else -1

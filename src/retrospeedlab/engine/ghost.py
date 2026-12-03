from dataclasses import dataclass

from retrospeedlab.engine.cartridge import RAM_SIZE, Cartridge, on_title
from retrospeedlab.engine.pad import unpacked

CATCH_UP_FRAMES = 60
OWN_NAME = "YOU"


@dataclass(slots=True, frozen=True)
class Death:
    area: int
    x: int
    y: int
    name: str


@dataclass(slots=True, frozen=True)
class Deaths:
    level: int
    spots: tuple[Death, ...]


NO_DEATHS = Deaths(-1, ())


@dataclass(slots=True, frozen=True)
class Attempt:
    cartridge: str
    version: str
    level: int
    area: int
    x: int
    y: int
    frame: int
    died: bool


class Ghost:
    def __init__(self, cartridge: Cartridge, inputs: bytes) -> None:
        self.cartridge = cartridge
        self.inputs = inputs
        self.ram = bytearray(RAM_SIZE)
        self.frame = 0
        cartridge.reset(self.ram, False)

    def follow(self, frame: int) -> None:
        if frame < self.frame:
            self.ram[:] = bytes(RAM_SIZE)
            self.cartridge.reset(self.ram, False)
            self.frame = 0
        end = min(frame, self.frame + CATCH_UP_FRAMES, len(self.inputs))
        for pressed in self.inputs[self.frame : end]:
            self.cartridge.step(self.ram, unpacked(pressed))
        self.frame = end


class Watch:
    def __init__(self, name: str, cartridge: Cartridge) -> None:
        self.name = name
        self.cartridge = cartridge
        self.spot: tuple[int, int, int] | None = None
        self.dead = False
        self.won = False
        self.fallen: list[Deaths] = []

    def power_on(self) -> None:
        self.spot, self.dead, self.won = None, False, False

    def attempt(self, ram: bytes, frame: int) -> Attempt | None:
        if on_title(ram) or self.cartridge.endless(ram):
            self.power_on()
            return None
        self.spot = self.cartridge.hero(ram) or self.spot
        dead, won = self.cartridge.dead(ram), self.cartridge.won(ram)
        ended = (dead and not self.dead) or (won and not self.won)
        self.dead, self.won = dead, won
        if not ended or self.spot is None:
            return None
        level, (area, x, y) = self.cartridge.level(ram), self.spot
        if dead:
            self.fallen.append(Deaths(level, (Death(area, x, y, OWN_NAME),)))
        return Attempt(self.name, self.cartridge.VERSION, level, area, x, y, frame, dead)

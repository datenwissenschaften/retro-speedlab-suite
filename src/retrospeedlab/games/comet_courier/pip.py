from dataclasses import dataclass

from retrospeedlab.games.comet_courier.layout import (
    COYOTE,
    DASH_READY,
    DASH_TIMER,
    DASH_VX,
    DASH_VY,
    FACING,
    GROUND_FRAMES,
    GROUNDED,
    HEAT,
    INVULNERABLE,
    JUMP_BUFFER,
    PLAYER_VX,
    PLAYER_VY,
    PLAYER_X,
    PLAYER_Y,
    WALL,
)
from retrospeedlab.games.comet_courier.tuning import BLAZE_HEAT, PLAYER_HEIGHT, PLAYER_WIDTH
from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, signed_triple, signed_word, triple

LEFT_FACING = 1
PIXEL_SHIFT = 8


@dataclass(slots=True)
class Pip:
    x: int
    y: int
    vx: int
    vy: int
    grounded: int
    facing: int
    dash_timer: int
    dash_ready: int
    invulnerable: int
    jump_buffer: int
    coyote: int
    ground_frames: int
    dash_vx: int
    dash_vy: int
    heat: int
    wall: int

    @property
    def left(self) -> int:
        return self.x >> PIXEL_SHIFT

    @property
    def top(self) -> int:
        return self.y >> PIXEL_SHIFT

    @property
    def right(self) -> int:
        return self.left + PLAYER_WIDTH - 1

    @property
    def bottom(self) -> int:
        return self.top + PLAYER_HEIGHT - 1

    @property
    def blazing(self) -> bool:
        return self.heat >= BLAZE_HEAT

    @property
    def direction(self) -> int:
        return -1 if self.facing == LEFT_FACING else 1

    def overlaps(self, left: int, top: int, width: int, height: int) -> bool:
        return self.left < left + width and left <= self.right and self.top < top + height and top <= self.bottom

    def place(self, left: int, top: int) -> None:
        self.x, self.y = left << PIXEL_SHIFT, top << PIXEL_SHIFT


def load_pip(ram: Memory) -> Pip:
    return Pip(
        x=triple(ram, PLAYER_X),
        y=signed_triple(ram, PLAYER_Y),
        vx=signed_word(ram, PLAYER_VX),
        vy=signed_word(ram, PLAYER_VY),
        grounded=ram[GROUNDED],
        facing=ram[FACING],
        dash_timer=ram[DASH_TIMER],
        dash_ready=ram[DASH_READY],
        invulnerable=ram[INVULNERABLE],
        jump_buffer=ram[JUMP_BUFFER],
        coyote=ram[COYOTE],
        ground_frames=ram[GROUND_FRAMES],
        dash_vx=signed_word(ram, DASH_VX),
        dash_vy=signed_word(ram, DASH_VY),
        heat=ram[HEAT],
        wall=ram[WALL],
    )


def store_pip(ram: bytearray, pip: Pip) -> None:
    set_triple(ram, PLAYER_X, pip.x)
    set_triple(ram, PLAYER_Y, pip.y)
    set_word(ram, PLAYER_VX, pip.vx)
    set_word(ram, PLAYER_VY, pip.vy)
    set_word(ram, DASH_VX, pip.dash_vx)
    set_word(ram, DASH_VY, pip.dash_vy)
    for address, value in (
        (GROUNDED, pip.grounded),
        (FACING, pip.facing),
        (DASH_TIMER, pip.dash_timer),
        (DASH_READY, pip.dash_ready),
        (INVULNERABLE, pip.invulnerable),
        (JUMP_BUFFER, pip.jump_buffer),
        (COYOTE, pip.coyote),
        (GROUND_FRAMES, min(255, pip.ground_frames)),
        (HEAT, pip.heat),
        (WALL, pip.wall),
    ):
        ram[address] = value

from dataclasses import dataclass

from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, signed_triple, signed_word, triple
from retrospeedlab.games.sumspire.layout import (
    COYOTE,
    FACING,
    GROUND_FRAMES,
    GROUNDED,
    GULP,
    HERO_VX,
    HERO_VY,
    HERO_X,
    HERO_Y,
    INVULNERABLE,
    JUMP_BUFFER,
    LUNGE_READY,
    LUNGE_TIMER,
    SIZE,
    SPRUNG,
)
from retrospeedlab.games.sumspire.tuning import BODY_SIZES

LEFT_FACING = 1
PIXEL_SHIFT = 8
BYTE_LIMIT = 255


@dataclass(slots=True)
class Glub:
    x: int
    y: int
    vx: int
    vy: int
    grounded: int
    facing: int
    lunge_timer: int
    lunge_ready: int
    invulnerable: int
    jump_buffer: int
    coyote: int
    size: int
    gulp: int
    ground_frames: int
    sprung: int

    @property
    def width(self) -> int:
        return BODY_SIZES[self.size][0]

    @property
    def height(self) -> int:
        return BODY_SIZES[self.size][1]

    @property
    def left(self) -> int:
        return self.x >> PIXEL_SHIFT

    @property
    def top(self) -> int:
        return self.y >> PIXEL_SHIFT

    @property
    def right(self) -> int:
        return self.left + self.width - 1

    @property
    def bottom(self) -> int:
        return self.top + self.height - 1

    @property
    def center_x(self) -> int:
        return self.left + self.width // 2

    @property
    def center_y(self) -> int:
        return self.top + self.height // 2

    @property
    def direction(self) -> int:
        return -1 if self.facing == LEFT_FACING else 1

    @property
    def box(self) -> tuple[int, int, int, int]:
        return self.left, self.top, self.right, self.bottom

    def overlaps(self, left: int, top: int, width: int, height: int) -> bool:
        return self.left < left + width and left <= self.right and self.top < top + height and top <= self.bottom

    def place(self, left: int, top: int) -> None:
        self.x, self.y = left << PIXEL_SHIFT, top << PIXEL_SHIFT


def load_glub(ram: Memory) -> Glub:
    return Glub(
        x=triple(ram, HERO_X),
        y=signed_triple(ram, HERO_Y),
        vx=signed_word(ram, HERO_VX),
        vy=signed_word(ram, HERO_VY),
        grounded=ram[GROUNDED],
        facing=ram[FACING],
        lunge_timer=ram[LUNGE_TIMER],
        lunge_ready=ram[LUNGE_READY],
        invulnerable=ram[INVULNERABLE],
        jump_buffer=ram[JUMP_BUFFER],
        coyote=ram[COYOTE],
        size=ram[SIZE],
        gulp=ram[GULP],
        ground_frames=ram[GROUND_FRAMES],
        sprung=ram[SPRUNG],
    )


def store_glub(ram: bytearray, glub: Glub) -> None:
    if glub.x < 0:
        raise ValueError(f"Glub left the tower at x {glub.x}")
    set_triple(ram, HERO_X, glub.x)
    set_triple(ram, HERO_Y, glub.y)
    set_word(ram, HERO_VX, glub.vx)
    set_word(ram, HERO_VY, glub.vy)
    for address, value in (
        (GROUNDED, glub.grounded),
        (FACING, glub.facing),
        (LUNGE_TIMER, glub.lunge_timer),
        (LUNGE_READY, glub.lunge_ready),
        (INVULNERABLE, glub.invulnerable),
        (JUMP_BUFFER, glub.jump_buffer),
        (COYOTE, glub.coyote),
        (SIZE, glub.size),
        (GULP, glub.gulp),
        (GROUND_FRAMES, min(BYTE_LIMIT, glub.ground_frames)),
        (SPRUNG, glub.sprung),
    ):
        ram[address] = value

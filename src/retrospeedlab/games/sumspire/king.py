from dataclasses import dataclass

from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, signed_triple, signed_word, triple
from retrospeedlab.games.sumspire.layout import (
    KING_FACING,
    KING_FLASH,
    KING_STATE,
    KING_TIMER,
    KING_VALUE,
    KING_VX,
    KING_VY,
    KING_X,
    KING_Y,
)

GONE, REST, LEAP, FLEE = range(4)
KING_WIDTH, KING_HEIGHT = 48, 40
KING_BOX = (6, 8, 36, 32)
PIXEL_SHIFT = 8


@dataclass(slots=True)
class King:
    x: int
    y: int
    vx: int
    vy: int
    value: int
    state: int
    timer: int
    flash: int
    facing: int

    @property
    def left(self) -> int:
        return self.x >> PIXEL_SHIFT

    @property
    def top(self) -> int:
        return self.y >> PIXEL_SHIFT

    @property
    def center_x(self) -> int:
        return self.left + KING_WIDTH // 2

    @property
    def bottom(self) -> int:
        return self.top + KING_HEIGHT

    def rect(self) -> tuple[int, int, int, int]:
        left, top, width, height = KING_BOX
        return self.left + left, self.top + top, width, height


def load_king(ram: Memory) -> King:
    return King(
        x=triple(ram, KING_X),
        y=signed_triple(ram, KING_Y),
        vx=signed_word(ram, KING_VX),
        vy=signed_word(ram, KING_VY),
        value=triple(ram, KING_VALUE),
        state=ram[KING_STATE],
        timer=ram[KING_TIMER],
        flash=ram[KING_FLASH],
        facing=ram[KING_FACING],
    )


def store_king(ram: bytearray, king: King) -> None:
    set_triple(ram, KING_X, king.x)
    set_triple(ram, KING_Y, king.y)
    set_word(ram, KING_VX, king.vx)
    set_word(ram, KING_VY, king.vy)
    set_triple(ram, KING_VALUE, king.value)
    ram[KING_STATE], ram[KING_TIMER], ram[KING_FLASH], ram[KING_FACING] = (
        king.state,
        king.timer,
        king.flash,
        king.facing,
    )

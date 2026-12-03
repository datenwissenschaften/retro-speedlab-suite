from retrospeedlab.games.duskstep.layout import (
    BLOCKED_TIMER,
    COMBO,
    COYOTE,
    FOX_VY,
    FOX_X,
    FOX_Y,
    GROUND_FRAMES,
    GROUNDED,
    JUMP_BUFFER,
    LANDING_SQUASH,
    LAYER,
    STUMBLING,
    SWAP_COOLDOWN,
)
from retrospeedlab.games.duskstep.stage import column
from retrospeedlab.games.duskstep.tuning import (
    BAND_TOPS,
    BASE_SPEED,
    COMBO_STEP,
    COUNT_LIMIT,
    FOX_HEIGHT,
    FOX_LEAD,
    FOX_WIDTH,
    MOST_COMBO,
    RAIL_BOOST,
    STANDING_Y,
    SUBPIXELS,
    TILE,
)
from retrospeedlab.games.shared.ram import Memory, set_word, signed_word, word

SHIFT = 4
X_BYTES = 4
RESET_TIMERS = (GROUND_FRAMES, COYOTE, JUMP_BUFFER, STUMBLING, SWAP_COOLDOWN, LANDING_SQUASH, BLOCKED_TIMER)


def fox_x(ram: Memory) -> int:
    return int.from_bytes(ram[FOX_X : FOX_X + X_BYTES], "little")


def set_fox_x(ram: bytearray, value: int) -> None:
    ram[FOX_X : FOX_X + X_BYTES] = max(0, value).to_bytes(X_BYTES, "little")


def fox_px(ram: Memory) -> int:
    return fox_x(ram) >> SHIFT


def fox_y(ram: Memory) -> int:
    return signed_word(ram, FOX_Y)


def fox_py(ram: Memory) -> int:
    return fox_y(ram) >> SHIFT


def layer(ram: Memory) -> int:
    return ram[LAYER] % 2


def camera(ram: Memory) -> int:
    return max(0, fox_px(ram) - FOX_LEAD)


def screen_spot(ram: Memory, band: int) -> tuple[int, int]:
    return fox_px(ram) - camera(ram) + FOX_WIDTH // 2, BAND_TOPS[band] + fox_py(ram) + FOX_HEIGHT // 2


def on_rail(ram: Memory) -> bool:
    return bool(ram[GROUNDED]) and column(ram, layer(ram), (fox_px(ram) + FOX_WIDTH // 2) // TILE).rail


def speed(ram: Memory) -> int:
    return BASE_SPEED + min(ram[COMBO], MOST_COMBO) * COMBO_STEP + (RAIL_BOOST if on_rail(ram) else 0)


def bump(ram: bytearray, address: int) -> None:
    set_word(ram, address, min(COUNT_LIMIT, word(ram, address) + 1))


def place_fox(ram: bytearray, px: int, band: int) -> None:
    set_fox_x(ram, px * SUBPIXELS)
    set_word(ram, FOX_Y, STANDING_Y * SUBPIXELS)
    set_word(ram, FOX_VY, 0)
    ram[LAYER], ram[GROUNDED], ram[COMBO] = band, 1, 0
    for address in RESET_TIMERS:
        ram[address] = 0

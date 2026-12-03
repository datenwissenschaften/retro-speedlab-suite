from retrospeedlab.games.duskstep.codes import DUST, FELL, JUMP, LAND, SPIKED, STUMBLE, TOP_SPEED, TOP_SPEED_BANNER
from retrospeedlab.games.duskstep.collide import footing_row, solid_box, spiked, supported
from retrospeedlab.games.duskstep.effects import banner, burst, signal
from retrospeedlab.games.duskstep.fox import (
    SHIFT,
    bump,
    fox_px,
    fox_py,
    fox_x,
    fox_y,
    layer,
    on_rail,
    screen_spot,
    set_fox_x,
    speed,
)
from retrospeedlab.games.duskstep.layout import (
    BEST_COMBO,
    COMBO,
    COYOTE,
    FOX_VY,
    FOX_Y,
    GROUND_FRAMES,
    GROUNDED,
    JUMP_BUFFER,
    JUMPS,
    LANDING_SQUASH,
    STUMBLES,
    STUMBLING,
    SWAP_COOLDOWN,
)
from retrospeedlab.games.duskstep.swap import try_swap
from retrospeedlab.games.duskstep.tuning import (
    BAND_HEIGHT,
    BUFFER_FRAMES,
    BYTE_LIMIT,
    CLEAN_AIR,
    COYOTE_FRAMES,
    DECAY_FRAMES,
    FALL_LIMIT,
    FOX_HEIGHT,
    FOX_WIDTH,
    GRAVITY,
    HOLD_GRAVITY,
    JUMP_SPEED,
    MOST_COMBO,
    SQUASH_FRAMES,
    STEP_ASSIST,
    STUMBLE_FRAMES,
    SUBPIXELS,
    TILE,
)
from retrospeedlab.games.shared.pad import A, B
from retrospeedlab.games.shared.ram import set_word, signed_word


def raise_combo(ram: bytearray) -> None:
    if ram[COMBO] >= MOST_COMBO:
        return
    ram[COMBO] += 1
    ram[BEST_COMBO] = max(ram[BEST_COMBO], ram[COMBO])
    if ram[COMBO] == MOST_COMBO:
        signal(ram, TOP_SPEED)
        banner(ram, TOP_SPEED_BANNER)


def land(ram: bytearray, top: int) -> None:
    set_word(ram, FOX_Y, (top - FOX_HEIGHT) * SUBPIXELS)
    set_word(ram, FOX_VY, 0)
    if ram[GROUND_FRAMES] >= CLEAN_AIR:
        raise_combo(ram)
    ram[GROUNDED], ram[GROUND_FRAMES], ram[LANDING_SQUASH] = 1, 0, SQUASH_FRAMES
    signal(ram, LAND)
    x, y = screen_spot(ram, layer(ram))
    burst(ram, (x, y + FOX_HEIGHT // 2), DUST, 3, 1)


def take_off(ram: bytearray) -> None:
    set_word(ram, FOX_VY, -JUMP_SPEED)
    ram[GROUNDED] = ram[COYOTE] = ram[JUMP_BUFFER] = ram[GROUND_FRAMES] = 0
    bump(ram, JUMPS)
    signal(ram, JUMP)


def stumble(ram: bytearray, wall: int) -> None:
    set_fox_x(ram, (wall - FOX_WIDTH) * SUBPIXELS)
    ram[STUMBLING], ram[COMBO] = STUMBLE_FRAMES, 0
    bump(ram, STUMBLES)
    signal(ram, STUMBLE)


def step_up(ram: bytearray, x: int, lift: int) -> bool:
    left, top = x >> SHIFT, fox_py(ram) - lift
    if signed_word(ram, FOX_VY) < 0 or solid_box(ram, layer(ram), left, top):
        return False
    if not supported(ram, layer(ram), left, top):
        return False
    set_fox_x(ram, x)
    if ram[GROUNDED]:
        set_word(ram, FOX_Y, top * SUBPIXELS)
    else:
        land(ram, top + FOX_HEIGHT)
    return True


def run(ram: bytearray) -> None:
    if ram[STUMBLING]:
        ram[STUMBLING] -= 1
        return
    x = fox_x(ram) + speed(ram)
    if not solid_box(ram, layer(ram), x >> SHIFT, fox_py(ram)):
        set_fox_x(ram, x)
        return
    if any(step_up(ram, x, lift) for lift in range(1, STEP_ASSIST + 1)):
        return
    stumble(ram, ((x >> SHIFT) + FOX_WIDTH - 1) // TILE * TILE)


def keep_footing(ram: bytearray) -> None:
    if supported(ram, layer(ram), fox_px(ram), fox_py(ram)):
        return
    ram[GROUNDED], ram[GROUND_FRAMES], ram[COYOTE] = 0, 0, COYOTE_FRAMES
    set_word(ram, FOX_VY, 0)


def rise(ram: bytearray, y: int) -> None:
    top = y >> SHIFT
    if top < 0:
        y, top = 0, 0
        set_word(ram, FOX_VY, 0)
    elif solid_box(ram, layer(ram), fox_px(ram), top):
        y = (top // TILE + 1) * TILE * SUBPIXELS
        set_word(ram, FOX_VY, 0)
    set_word(ram, FOX_Y, y)


def fall(ram: bytearray, holding: bool) -> int:
    velocity = min(FALL_LIMIT, signed_word(ram, FOX_VY) + (HOLD_GRAVITY if holding else GRAVITY))
    set_word(ram, FOX_VY, velocity)
    y = fox_y(ram) + velocity
    if velocity < 0:
        rise(ram, y)
        return 0
    old_bottom, new_bottom = fox_py(ram) + FOX_HEIGHT, (y >> SHIFT) + FOX_HEIGHT
    boundary = new_bottom // TILE * TILE
    if old_bottom <= boundary and footing_row(ram, layer(ram), fox_px(ram), boundary // TILE):
        land(ram, boundary)
        return 0
    set_word(ram, FOX_Y, y)
    return FELL if y >> SHIFT >= BAND_HEIGHT else 0


def tick(ram: bytearray) -> None:
    for address in (JUMP_BUFFER, COYOTE, SWAP_COOLDOWN):
        ram[address] = max(0, ram[address] - 1)
    ram[GROUND_FRAMES] = min(BYTE_LIMIT, ram[GROUND_FRAMES] + 1)
    if ram[GROUNDED] and ram[GROUND_FRAMES] >= DECAY_FRAMES and not on_rail(ram):
        ram[COMBO], ram[GROUND_FRAMES] = max(0, ram[COMBO] - 1), 0


def update_fox(ram: bytearray, held: int, pressed: int) -> int:
    if pressed & A:
        ram[JUMP_BUFFER] = BUFFER_FRAMES
    if pressed & B:
        try_swap(ram)
    if ram[JUMP_BUFFER] and (ram[GROUNDED] or ram[COYOTE]):
        take_off(ram)
    run(ram)
    if ram[GROUNDED]:
        keep_footing(ram)
    cause = 0 if ram[GROUNDED] else fall(ram, bool(held & A))
    tick(ram)
    if cause:
        return cause
    return SPIKED if spiked(ram, layer(ram), fox_px(ram), fox_py(ram)) else 0

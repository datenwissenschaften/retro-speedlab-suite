from collections.abc import Callable

from retrospeedlab.games.caromfist import cartridge
from retrospeedlab.games.caromfist.body import active_foes, foe_spot, hero_spot, sign
from retrospeedlab.games.caromfist.cargo import detour
from retrospeedlab.games.caromfist.codes import HITTABLE, PLAY
from retrospeedlab.games.caromfist.layout import ENGAGED, FOE_STATE, FRAME, HEALTH, MODE
from retrospeedlab.games.caromfist.tuning import FULL_HEALTH
from retrospeedlab.games.shared.pad import buttons_of

Done = Callable[[bytearray], bool]
SPACING = 16
LINE_UP = 3
CLOSE = 4
STRIDE = 2
STEPS = {
    (dx, dy): "+".join(
        name for name, on in (("LEFT", dx < 0), ("RIGHT", dx > 0), ("UP", dy < 0), ("DOWN", dy > 0)) if on
    )
    for dx in (-1, 0, 1)
    for dy in (-1, 0, 1)
}
BUTTONS = {names: buttons_of(names) for names in {*STEPS.values(), "A+LEFT", "A+RIGHT", "RIGHT"}}


def target(ram: bytearray) -> tuple[int, int] | None:
    hero = hero_spot(ram)
    foes = [foe_spot(ram, base) for base in active_foes(ram) if ram[base + FOE_STATE] in HITTABLE]
    return min(foes, key=lambda spot: abs(spot[0] - hero[0]) + abs(spot[1] - hero[1]), default=None)


def brawl(ram: bytearray) -> str:
    if ram[MODE] != PLAY:
        return ""
    if not ram[ENGAGED]:
        return "RIGHT"
    foe = target(ram)
    if foe is None:
        return ""
    (hx, hy), (fx, fy) = hero_spot(ram), foe
    side = sign(fx - hx) or 1
    gap = fx - side * SPACING - hx
    if abs(fy - hy) <= LINE_UP and abs(gap) <= CLOSE:
        return ("A+RIGHT" if side > 0 else "A+LEFT") if ram[FRAME] % 2 else ""
    dx = sign(gap) if abs(gap) > CLOSE else 0
    around = detour(ram, (hx + dx * STRIDE, hy))
    return STEPS[(dx, around or (sign(fy - hy) if abs(fy - hy) > LINE_UP else 0))]


def fight(ram: bytearray, done: Done, limit: int) -> int:
    for frame in range(limit):
        if done(ram):
            return frame
        ram[HEALTH] = FULL_HEALTH
        cartridge.step(ram, BUTTONS[brawl(ram)])
    return limit

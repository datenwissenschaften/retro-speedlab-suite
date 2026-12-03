from retrospeedlab.games.goose_joust.body import Gait, Ledge, move_body, spot
from retrospeedlab.games.goose_joust.codes import DUST, LAND
from retrospeedlab.games.goose_joust.effects import particle
from retrospeedlab.games.goose_joust.layout import BODY_GROUND, CHAIN, HERO, INVULNERABLE, STUN
from retrospeedlab.games.goose_joust.tuning import HERO_FLAP_PUSH, HERO_LIFT, HERO_RUN_SPEED, HERO_TOP_SPEED
from retrospeedlab.games.shared.pad import LEFT, RIGHT, A

HERO_GAIT = Gait(HERO_TOP_SPEED, HERO_LIFT, HERO_FLAP_PUSH, HERO_RUN_SPEED)
DUST_SPREAD = (-6, 6)


def update_hero(ram: bytearray, held: int, pressed: int, ledges: tuple[Ledge, ...], frame: int) -> int:
    ram[INVULNERABLE] = max(0, ram[INVULNERABLE] - 1)
    ram[STUN] = max(0, ram[STUN] - 1)
    push = bool(held & RIGHT) - bool(held & LEFT)
    flap = bool(pressed & A) and not ram[STUN]
    events = move_body(ram, HERO, push, flap, HERO_GAIT, ledges, frame)
    if ram[HERO + BODY_GROUND]:
        ram[CHAIN] = 0
    if events & LAND:
        x, y = spot(ram, HERO)
        for dx in DUST_SPREAD:
            particle(ram, x + dx, y, DUST, dx & 0xFF)
    return events

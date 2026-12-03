from retrospeedlab.games.deepset.body import Box, block_spot, hero_box, hero_pixel, overlaps
from retrospeedlab.games.deepset.codes import (
    ALIVE,
    CHIP,
    DUST,
    ENCASE,
    ENCASED,
    GONE,
    POP_SMASH,
    SMASH,
    SPARK,
    SPIT,
    SPITTER,
    STOMP,
    STOMPABLE,
)
from retrospeedlab.games.deepset.combo import score_kill
from retrospeedlab.games.deepset.effects import burst, popup, shake, signal
from retrospeedlab.games.deepset.grid import Depth, Foe
from retrospeedlab.games.deepset.harm import hurt
from retrospeedlab.games.deepset.layout import (
    AMMO,
    DEPTH_CLOCK,
    DIVING,
    FOE_SIZE,
    FOE_STATE,
    FOE_X,
    FOE_Y,
    FOES,
    GROUNDED,
    HERO_VY,
)
from retrospeedlab.games.deepset.motion import foe_spot
from retrospeedlab.games.deepset.pellets import launch
from retrospeedlab.games.deepset.tuning import (
    BLOCK_WIDTH,
    FOE_BOX,
    HERO_HEIGHT,
    MAX_AMMO,
    SPIT_EVERY,
    SPIT_REACH,
    STOMP_BOUNCE,
    STOMP_DEPTH,
    WAKE_RANGE,
)
from retrospeedlab.games.shared.ram import Memory, set_word, signed_word, word

STOMP_SHAKE = 3
STRIKE_REACH = 32
FOE_CENTER = FOE_BOX // 2


def foe_state(ram: Memory, slot: int) -> int:
    return ram[FOES + slot * FOE_SIZE + FOE_STATE]


def foe_box(ram: Memory, foe: Foe) -> Box:
    x, y = foe_spot(foe, word(ram, DEPTH_CLOCK))
    return x, y, FOE_BOX, FOE_BOX


def block_box(ram: Memory, slot: int) -> Box:
    left, top = block_spot(ram, slot)
    return left, top, BLOCK_WIDTH, FOE_BOX


def wake_foes(ram: bytearray, depth: Depth) -> None:
    for slot in range(len(depth.foes)):
        ram[FOES + slot * FOE_SIZE + FOE_STATE] = ALIVE


def encase(ram: bytearray, slot: int, box: Box) -> None:
    base = FOES + slot * FOE_SIZE
    ram[base + FOE_STATE] = ENCASED
    set_word(ram, base + FOE_X, box[0])
    set_word(ram, base + FOE_Y, box[1])
    center = (box[0] + FOE_CENTER, box[1] + FOE_CENTER)
    score_kill(ram, center)
    signal(ram, ENCASE)
    burst(ram, center, CHIP, 8, 10)


def strike_foes(ram: bytearray, depth: Depth, sweep: Box) -> bool:
    for slot in depth.nearby(sweep[1], STRIKE_REACH):
        state = foe_state(ram, slot)
        if state == ALIVE and overlaps(sweep, box := foe_box(ram, depth.foes[slot])):
            encase(ram, slot, box)
            return True
        if state == ENCASED and overlaps(sweep, block_box(ram, slot)):
            return True
    return False


def defeat(ram: bytearray, slot: int, box: Box) -> None:
    ram[FOES + slot * FOE_SIZE + FOE_STATE] = GONE
    center = (box[0] + FOE_CENTER, box[1] + FOE_CENTER)
    score_kill(ram, center)
    burst(ram, center, SPARK, 8, 12)
    burst(ram, center, DUST, 4, 6)


def stomp(ram: bytearray, slot: int, box: Box) -> None:
    defeat(ram, slot, box)
    set_word(ram, HERO_VY, -STOMP_BOUNCE)
    ram[AMMO] = MAX_AMMO
    signal(ram, STOMP)
    shake(ram, STOMP_SHAKE)


def plow(ram: bytearray, slot: int, box: Box) -> None:
    defeat(ram, slot, box)
    popup(ram, (box[0] + FOE_CENTER, box[1]), POP_SMASH, 0)
    signal(ram, SMASH)


def touch(ram: bytearray, slot: int, foe: Foe, box: Box) -> None:
    hero = hero_box(ram)
    if not overlaps(hero, box):
        return
    from_above = signed_word(ram, HERO_VY) >= 0 and not ram[GROUNDED] and hero[1] + HERO_HEIGHT <= box[1] + STOMP_DEPTH
    if from_above and foe.kind in STOMPABLE:
        (plow if ram[DIVING] else stomp)(ram, slot, box)
        return
    hurt(ram)
    if from_above:
        set_word(ram, HERO_VY, -STOMP_BOUNCE)


def spit(ram: bytearray, foe: Foe, box: Box) -> None:
    if (word(ram, DEPTH_CLOCK) + foe.phase) % SPIT_EVERY:
        return
    hero = hero_box(ram)
    if abs(hero[1] - box[1]) > SPIT_REACH:
        return
    launch(ram, (box[0] + FOE_CENTER, box[1] + FOE_CENTER), (hero[0] + hero[2] // 2, hero[1] + hero[3] // 2))
    signal(ram, SPIT)


def update_foes(ram: bytearray, depth: Depth) -> None:
    for slot in depth.nearby(hero_pixel(ram)[1], WAKE_RANGE):
        if foe_state(ram, slot) != ALIVE:
            continue
        foe = depth.foes[slot]
        box = foe_box(ram, foe)
        if foe.kind == SPITTER:
            spit(ram, foe, box)
        touch(ram, slot, foe, box)

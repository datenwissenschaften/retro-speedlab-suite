from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.body import DIRECTIONS, hero_center, place_hero, settle
from retrospeedlab.games.blinkwisp.codes import BLINK, DENY, GLINT, POOF, THROW
from retrospeedlab.games.blinkwisp.effects import feat, signal, spark
from retrospeedlab.games.blinkwisp.layout import (
    BLINK_FROM_X,
    BLINK_FROM_Y,
    BLINK_GLOW,
    FACING,
    WISP_BOUNCES,
    WISP_COOLDOWN,
    WISP_FLYING,
    WISP_LIFE,
    WISP_MIRROR,
    WISP_X,
    WISP_Y,
)
from retrospeedlab.games.blinkwisp.moths import burn_near
from retrospeedlab.games.blinkwisp.tuning import BLINK_SHIELD, BURST_REACH
from retrospeedlab.games.blinkwisp.tuning import WISP_COOLDOWN as COOLDOWN_FRAMES
from retrospeedlab.games.blinkwisp.tuning import WISP_LIFE as LIFE_FRAMES
from retrospeedlab.games.blinkwisp.wisp import NO_MIRROR, fizzle, reset_trail, set_heading, stow, wisp_center
from retrospeedlab.games.shared.pad import A, B
from retrospeedlab.games.shared.ram import set_word


def throw(ram: bytearray) -> None:
    x, y = hero_center(ram)
    set_word(ram, WISP_X, x)
    set_word(ram, WISP_Y, y)
    reset_trail(ram, x, y)
    set_heading(ram, *DIRECTIONS[ram[FACING]])
    ram[WISP_FLYING], ram[WISP_LIFE], ram[WISP_BOUNCES], ram[WISP_MIRROR] = 1, LIFE_FRAMES, 0, NO_MIRROR
    signal(ram, THROW)


def blink(ram: bytearray, room: Room) -> None:
    spot = settle(ram, room, *wisp_center(ram))
    if spot is None:
        signal(ram, DENY)
        return
    origin = hero_center(ram)
    ram[BLINK_FROM_X], ram[BLINK_FROM_Y] = max(0, min(255, origin[0])), max(0, min(255, origin[1]))
    spark(ram, *origin, POOF)
    place_hero(ram, *spot)
    stow(ram)
    ram[BLINK_GLOW] = BLINK_SHIELD
    ram[WISP_COOLDOWN] = BLINK_SHIELD + COOLDOWN_FRAMES
    spark(ram, *spot, GLINT)
    signal(ram, BLINK)
    feat(ram, *spot, 0)
    burn_near(ram, *spot, BURST_REACH)


def use_hands(ram: bytearray, room: Room, pressed: int) -> None:
    if ram[WISP_FLYING]:
        if pressed & A:
            blink(ram, room)
        elif pressed & B:
            fizzle(ram)
    elif pressed & A and not ram[WISP_COOLDOWN]:
        throw(ram)

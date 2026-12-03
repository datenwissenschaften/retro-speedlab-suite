from retrospeedlab.games.sumspire.codes import AFRAID, DEFEATED, FEAST, KING, MINION, MUSIC, QUAKE, ROARS
from retrospeedlab.games.sumspire.effects import banner, flash, shake, signal, swallow
from retrospeedlab.games.sumspire.feast import feed, foe_rect, power_of
from retrospeedlab.games.sumspire.floors import Floor
from retrospeedlab.games.sumspire.foes import foe_center, living
from retrospeedlab.games.sumspire.glub import Glub
from retrospeedlab.games.sumspire.harm import clash, hurt
from retrospeedlab.games.sumspire.king import (
    FLEE,
    GONE,
    KING_HEIGHT,
    KING_WIDTH,
    LEAP,
    PIXEL_SHIFT,
    REST,
    King,
    load_king,
    store_king,
)
from retrospeedlab.games.sumspire.layout import FOE_KIND, MODE, MODE_TIMER, SPAWN_TIMER
from retrospeedlab.games.sumspire.minions import feed_king, update_minions
from retrospeedlab.games.sumspire.motion import sign
from retrospeedlab.games.sumspire.tuning import DEFEATED_FRAMES, SCREEN_WIDTH, TILE, VIEW_HEIGHT
from retrospeedlab.games.sumspire.waves import launch_waves, update_waves

KING_START = 8_000_000
FIRST_REST = 90
REST_FRAMES = 64
FLEE_PAUSE = 18
LEAP_RISE = 0x500
LEAP_LIMIT = 0x300
LEAP_AIRTIME = 53
FLEE_SPEED = 0x240
FLEE_RISE = 0x300
KING_GRAVITY = 0x30
FIRST_SPAWN = 40
QUAKE_SHAKE = 12
DEVOUR_SHAKE = 30
LEFT_BOUND = TILE
RIGHT_BOUND = SCREEN_WIDTH - TILE - KING_WIDTH
GROUND = VIEW_HEIGHT - TILE


def spawn_king(ram: bytearray, floor: Floor) -> None:
    if floor.king is None:
        return
    column, row = floor.king
    left, top = column * TILE + TILE // 2 - KING_WIDTH // 2, (row + 1) * TILE - KING_HEIGHT
    store_king(ram, King(left << PIXEL_SHIFT, top << PIXEL_SHIFT, 0, 0, KING_START, REST, FIRST_REST, 0, 0))
    ram[SPAWN_TIMER] = FIRST_SPAWN


def grounded(king: King) -> bool:
    return king.bottom >= GROUND and king.vy == 0


def fly(king: King) -> bool:
    king.x += king.vx
    if not LEFT_BOUND <= king.left <= RIGHT_BOUND:
        king.x = max(LEFT_BOUND, min(RIGHT_BOUND, king.left)) << PIXEL_SHIFT
        king.vx = -king.vx
    king.y += king.vy
    king.vy += KING_GRAVITY
    if king.bottom < GROUND:
        return False
    king.y, king.vy, king.vx = (GROUND - KING_HEIGHT) << PIXEL_SHIFT, 0, 0
    return True


def leap(king: King, glub: Glub) -> None:
    distance = glub.center_x - king.center_x
    king.vx = max(-LEAP_LIMIT, min(LEAP_LIMIT, (distance << PIXEL_SHIFT) // LEAP_AIRTIME))
    king.vy, king.state, king.facing = -LEAP_RISE, LEAP, int(distance < 0)


def flee(king: King, glub: Glub) -> None:
    king.timer = max(0, king.timer - 1)
    if king.timer or not grounded(king):
        return
    away = sign(king.center_x - glub.center_x) or 1
    king.vx, king.vy, king.timer, king.facing = away * FLEE_SPEED, -FLEE_RISE, FLEE_PAUSE, int(away < 0)


def think(ram: bytearray, king: King, glub: Glub) -> None:
    afraid = power_of(ram) > king.value
    if king.state == REST and afraid:
        king.state, king.timer = FLEE, 0
        banner(ram, AFRAID)
    elif king.state == FLEE and not afraid and grounded(king):
        king.state, king.timer = REST, REST_FRAMES
        banner(ram, ROARS)
    if king.state == FLEE:
        flee(king, glub)
    elif king.state == REST:
        king.timer = max(0, king.timer - 1)
        if not king.timer:
            leap(king, glub)
    if fly(king) and king.state == LEAP:
        king.state, king.timer = REST, REST_FRAMES
        launch_waves(ram, king.center_x)
        signal(ram, QUAKE)
        shake(ram, QUAKE_SHAKE)


def devour(ram: bytearray, king: King, glub: Glub) -> None:
    swallow(ram, king.left, king.top, KING)
    feed(ram, glub, king.value, king.center_x, king.top)
    king.state = GONE
    ram[MODE], ram[MODE_TIMER] = DEFEATED, DEFEATED_FRAMES
    signal(ram, FEAST | MUSIC)
    shake(ram, DEVOUR_SHAKE)
    flash(ram)


def meet_king(ram: bytearray, king: King, glub: Glub) -> None:
    if not glub.overlaps(*king.rect()):
        return
    power = power_of(ram)
    if power > king.value:
        devour(ram, king, glub)
    elif power == king.value:
        clash(ram, glub, king.center_x, king.value)
    else:
        hurt(ram, glub, king.center_x, king.value)


def update_boss(ram: bytearray, floor: Floor, glub: Glub) -> None:
    king = load_king(ram)
    if king.state == GONE:
        return
    king.flash = max(0, king.flash - 1)
    think(ram, king, glub)
    store_king(ram, king)
    update_minions(ram, floor, king.center_x)
    for base in living(ram):
        if ram[base + FOE_KIND] == MINION and rects_touch(foe_rect(ram, base, 0), king.rect()):
            feed_king(ram, base, *foe_center(ram, base))
    update_waves(ram, glub)
    king = load_king(ram)
    meet_king(ram, king, glub)
    store_king(ram, king)


def rects_touch(first: tuple[int, int, int, int], second: tuple[int, int, int, int]) -> bool:
    (left, top, width, height), (other_left, other_top, other_width, other_height) = first, second
    return (
        left < other_left + other_width
        and other_left < left + width
        and top < other_top + other_height
        and (other_top < top + height)
    )

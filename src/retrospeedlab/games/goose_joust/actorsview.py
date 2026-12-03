import pyxel

from retrospeedlab.games.goose_joust.body import spot, velocity
from retrospeedlab.games.goose_joust.breeds import BREEDS
from retrospeedlab.games.goose_joust.codes import CORMORANT, DAZED, DIVING, HATCHING, SWIMMING, TUMBLE
from retrospeedlab.games.goose_joust.draw import faded, glow, haloed_sprite, solid, tinted, wrapped_sprite
from retrospeedlab.games.goose_joust.eggs import laid
from retrospeedlab.games.goose_joust.layout import (
    BODY_FACING,
    BODY_FLAP,
    BODY_GROUND,
    EGG_LIFE,
    FRAME,
    HERO,
    INVULNERABLE,
    MODE,
    RIVAL_KIND,
    RIVAL_STATE,
    RIVAL_TIMER,
)
from retrospeedlab.games.goose_joust.palette import GOLD, INK, WHITE
from retrospeedlab.games.goose_joust.riders import present
from retrospeedlab.games.goose_joust.tuning import FLAP_FRAMES, HATCH_WARNING
from retrospeedlab.games.shared.ram import Memory, word

HALF, TALL = 8, 16
EGG_HALF, EGG_TALL = 4, 8
BLINK_EVERY = 4
WALK_STEP = 4
CRACK_FRAMES = 60
STAR_RADIUS = 7


def shadow(x: int, y: int, width: int) -> None:
    faded(0.35)
    pyxel.elli(x - width // 2, y - 1, width, 3, INK)
    solid()


def goose_look(ram: Memory) -> str:
    if ram[MODE] == TUMBLE:
        return "Goose tumble"
    if ram[HERO + BODY_GROUND]:
        moving = velocity(ram, HERO)[0] != 0
        return "Goose walk" if moving and spot(ram, HERO)[0] // WALK_STEP % 2 else "Goose stand"
    return "Goose flap" if ram[HERO + BODY_FLAP] > FLAP_FRAMES // 2 else "Goose glide"


def draw_hero(ram: Memory, halo: int | None) -> None:
    x, y = spot(ram, HERO)
    if ram[INVULNERABLE] and ram[FRAME] // BLINK_EVERY % 2:
        return
    if ram[HERO + BODY_GROUND]:
        shadow(x, y, 12)
    haloed_sprite(goose_look(ram), x - HALF, y - TALL, bool(ram[HERO + BODY_FACING]), halo)


def rival_look(ram: Memory, base: int) -> str:
    kind, state = ram[base + RIVAL_KIND], ram[base + RIVAL_STATE]
    name = BREEDS[kind].name.capitalize()
    if kind == CORMORANT and state == SWIMMING:
        return "Cormorant swim"
    if state == DIVING:
        return f"{name} down"
    return f"{name} up" if ram[base + BODY_FLAP] > FLAP_FRAMES // 2 else f"{name} down"


def dazed_stars(x: int, y: int, frame: int) -> None:
    for offset in (0, 128):
        turn = frame * 6 + offset
        dx = (turn % 256 - 128) * STAR_RADIUS // 128
        pyxel.pset(x + dx, y - TALL - 2 + (turn // 64) % 2, GOLD)


def draw_rival(ram: Memory, base: int, frame: int, halo: int | None) -> None:
    x, y = spot(ram, base)
    state = ram[base + RIVAL_STATE]
    look, flipped = rival_look(ram, base), bool(ram[base + BODY_FACING])
    if state != HATCHING:
        haloed_sprite(look, x - HALF, y - TALL, flipped, halo)
    else:
        glow(x, y - HALF, 4 + ram[base + RIVAL_TIMER] // 6, WHITE, 0.3)
        if frame // 2 % 2:
            tinted(WHITE)
        wrapped_sprite(look, x - HALF, y - TALL, flipped)
        pyxel.pal()
    if state == DAZED:
        dazed_stars(x, y, frame)


def draw_rivals(ram: Memory, halo: int | None) -> None:
    frame = ram[FRAME]
    for base in present(ram):
        draw_rival(ram, base, frame, halo)


def draw_eggs(ram: Memory) -> None:
    frame = ram[FRAME]
    for base in laid(ram):
        x, y = spot(ram, base)
        life = word(ram, base + EGG_LIFE)
        wobble = (frame // 3 % 2 * 2 - 1) if life < HATCH_WARNING else 0
        if ram[base + BODY_GROUND]:
            shadow(x, y, 8)
        wrapped_sprite("Egg cracked" if life < CRACK_FRAMES else "Egg", x - EGG_HALF + wobble, y - EGG_TALL, False)

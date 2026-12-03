from math import sqrt

import pyxel

from retrospeedlab.games.cinderhook import layout as at
from retrospeedlab.games.cinderhook.anchors import point_of
from retrospeedlab.games.cinderhook.codes import DYING, ROPE_FLYING, ROPE_TAUT, ROPE_WHIFF
from retrospeedlab.games.cinderhook.draw import glow, silhouette, sprite
from retrospeedlab.games.cinderhook.motion import hero_pixel
from retrospeedlab.games.cinderhook.palette import BARK, BONE, GOLD, ORANGE, RED, WOOD
from retrospeedlab.games.cinderhook.props import flame
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.cinderhook.tuning import PLAYFIELD_TOP, SUBPIXELS, TRAIL_FRAMES, WICK_MAX
from retrospeedlab.games.shared.ram import signed_byte, signed_word, triple, word

STRIDE_FRAMES = 5
STRIDE_LOOKS = ("Flick stride", "Flick stand", "Flick pass", "Flick stand")
TRAIL_RAMP = (GOLD, ORANGE, RED, BARK)
SPRITE_LEFT, SPRITE_TOP = 6, 12
HAND_RISE = 5
FUSE_DASH = 4
BURN_GLOW = 7
AIM_SCALE = 100
WHIFF_HALF = 6
LOW_FUSE = WICK_MAX // 4


def flick_look(ram: bytes) -> str:
    if ram[at.ROPE] == ROPE_TAUT:
        return "Flick swing"
    if not ram[at.GROUNDED]:
        return "Flick air"
    if ram[at.STRIDE]:
        return STRIDE_LOOKS[ram[at.STRIDE] // STRIDE_FRAMES % len(STRIDE_LOOKS)]
    return "Flick stand"


def head_flame(ram: bytes, x: int, y: int, frame: int) -> None:
    fuse = word(ram, at.WICK)
    if fuse < LOW_FUSE and frame // 4 % 2:
        return
    size = 1 + fuse * 3 // WICK_MAX
    lean = -signed_word(ram, at.HERO_VX) // 40
    glow(x, y - 2, size + 5, ORANGE, 0.2)
    flame(x + lean, y, size, frame)


def draw_flick(ram: bytes, camera: int, frame: int) -> None:
    if ram[at.MODE] == DYING:
        return
    x, y = hero_pixel(ram)
    x, y = x - camera, y + PLAYFIELD_TOP
    head_flame(ram, x, y - 11, frame)
    sprite(flick_look(ram), x - SPRITE_LEFT, y - SPRITE_TOP, bool(ram[at.FACING]))


def along(start: tuple[int, int], end: tuple[int, int], step: int, length: int) -> tuple[int, int]:
    step = min(length, step)
    return start[0] + (end[0] - start[0]) * step // length, start[1] + (end[1] - start[1]) * step // length


def fuse(start: tuple[int, int], end: tuple[int, int], frame: int) -> None:
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = max(1, int(sqrt(dx * dx + dy * dy)))
    pyxel.line(start[0] + 1, start[1], end[0] + 1, end[1], BARK)
    pyxel.line(start[0], start[1], end[0], end[1], BARK)
    for step in range(0, length, FUSE_DASH * 2):
        a, b = along(start, end, step, length), along(start, end, step + FUSE_DASH, length)
        pyxel.line(a[0], a[1], b[0], b[1], WOOD)
    hot = along(start, end, BURN_GLOW, length)
    pyxel.line(start[0], start[1], hot[0], hot[1], RED if frame % 2 else ORANGE)
    pyxel.circ(start[0], start[1], 1 + frame // 2 % 2, GOLD)
    pyxel.pset(start[0] + (frame % 3) - 1, start[1] - 2, BONE)


def hook_head(ram: bytes, camera: int) -> tuple[int, int]:
    return triple(ram, at.HEAD_X) // SUBPIXELS - camera, signed_word(ram, at.HEAD_Y) // SUBPIXELS + PLAYFIELD_TOP


def whiff_head(ram: bytes, hand: tuple[int, int]) -> tuple[int, int]:
    reach = word(ram, at.WICK) // SUBPIXELS
    out = (WHIFF_HALF - abs(ram[at.HANG] - WHIFF_HALF)) * reach // WHIFF_HALF
    aim = signed_byte(ram, at.AIM_X), signed_byte(ram, at.AIM_Y)
    return hand[0] + aim[0] * out // AIM_SCALE, hand[1] + aim[1] * out // AIM_SCALE


def draw_rope(ram: bytes, course: Course, camera: int, frame: int) -> None:
    if ram[at.MODE] == DYING:
        return
    x, y = hero_pixel(ram)
    hand = (x - camera, y + PLAYFIELD_TOP - HAND_RISE)
    state = ram[at.ROPE]
    if state == ROPE_TAUT:
        anchor = point_of(ram, course, ram[at.ANCHOR])
        fuse(hand, (anchor[0] - camera, anchor[1] + PLAYFIELD_TOP), frame)
        return
    if state not in (ROPE_FLYING, ROPE_WHIFF):
        return
    head = hook_head(ram, camera) if state == ROPE_FLYING else whiff_head(ram, hand)
    pyxel.line(hand[0], hand[1], head[0], head[1], WOOD)
    sprite("Hook", head[0] - 2, head[1] - 2, head[0] < hand[0])


def draw_trail(ram: bytes, camera: int) -> None:
    for slot in range(at.TRAIL_POINTS):
        base = at.TRAIL + slot * at.TRAIL_SIZE
        life = ram[base + at.TRAIL_LIFE]
        if not life:
            continue
        silhouette(TRAIL_RAMP[min(len(TRAIL_RAMP) - 1, (TRAIL_FRAMES - life) * len(TRAIL_RAMP) // TRAIL_FRAMES)])
        x = word(ram, base + at.TRAIL_X) - camera
        y = ram[base + at.TRAIL_Y] + PLAYFIELD_TOP
        pyxel.dither(0.6)
        sprite("Flick air", x - SPRITE_LEFT, y - SPRITE_TOP, bool(ram[at.FACING]))
        pyxel.dither(1.0)
        pyxel.pal()

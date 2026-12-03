import pyxel

from retrospeedlab.games.blinkwisp import layout as at
from retrospeedlab.games.blinkwisp.body import hero_center, settle
from retrospeedlab.games.blinkwisp.codes import ASH, DYING, EMBER, GLINT, PIT, POOF, SPARK
from retrospeedlab.games.blinkwisp.draw import glow, recolor, scaled_sprite, sprite
from retrospeedlab.games.blinkwisp.grid import current_room, hero_tile
from retrospeedlab.games.blinkwisp.moths import living, moth_center
from retrospeedlab.games.blinkwisp.palette import BONE, CYAN, DEEP, GOLD, INK, ORANGE, RED, TEAL
from retrospeedlab.games.blinkwisp.sheet import FONT
from retrospeedlab.games.blinkwisp.tuning import BLINK_SHIELD, DYING_FRAMES, SPARK_FRAMES
from retrospeedlab.games.blinkwisp.wisp import trail, wisp_center
from retrospeedlab.games.shared.font import write_shadowed
from retrospeedlab.games.shared.ram import word

FACING_LOOKS = (
    ("Nell side", False),
    ("Nell side", False),
    ("Nell down", False),
    ("Nell side", True),
    ("Nell side", True),
    ("Nell side", True),
    ("Nell up", False),
    ("Nell side", False),
)
SIDE_STRIDE = ("Nell side stride", "Nell side", "Nell side pass", "Nell side")
STRIDE_FRAMES = 7
SPRITE_LIFT = 11
FIRE = ((TEAL, RED), (CYAN, ORANGE), (BONE, GOLD))
GHOST = tuple((color, TEAL) for color in range(16))
FLASH = tuple((color, BONE) for color in range(16))
ORBIT = ((7, -13), (5, -15), (1, -16), (-3, -15), (-6, -13), (-3, -12), (1, -11), (5, -12))
SPARK_LOOKS = {SPARK: "Spark", EMBER: "Ember", ASH: "Ash", GLINT: "Glint", POOF: "Poof"}
GHOSTS = 3
COLD_TRAIL = (DEEP, TEAL, CYAN)
FIRE_TRAIL = (RED, ORANGE, GOLD)
LANDING_HALF = 7
BRACKET = 3
RING_GROWTH = 2
WISP_GLOW = 0.3


def nell_look(ram: bytes) -> tuple[str, bool]:
    name, flipped = FACING_LOOKS[ram[at.FACING]]
    if not ram[at.STRIDE]:
        return name, flipped
    phase = ram[at.STRIDE] // STRIDE_FRAMES % 4
    if name == "Nell side":
        return SIDE_STRIDE[phase], flipped
    return (f"{name} step", phase == 3) if phase % 2 else (name, flipped)


def draw_ghosts(ram: bytes, x: int, y: int, top: int) -> None:
    glow_left = ram[at.BLINK_GLOW]
    if not glow_left:
        return
    name, flipped = nell_look(ram)
    from_x, from_y = ram[at.BLINK_FROM_X], ram[at.BLINK_FROM_Y]
    pyxel.line(from_x, top + from_y, x, top + y, CYAN if glow_left % 2 else BONE)
    pyxel.circb(x, top + y, (BLINK_SHIELD - glow_left) * RING_GROWTH + 4, CYAN)
    recolor(GHOST)
    pyxel.dither(glow_left / 16)
    for index in range(GHOSTS):
        gx = from_x + (x - from_x) * index // GHOSTS
        gy = from_y + (y - from_y) * index // GHOSTS
        sprite(name, gx - 8, top + gy - SPRITE_LIFT, flipped)
    pyxel.dither(1.0)
    pyxel.pal()


def draw_falling(ram: bytes, x: int, y: int, top: int) -> None:
    left = ram[at.MODE_TIMER] / DYING_FRAMES
    scaled_sprite("Nell hurt", x - 8, top + y - 8, max(0.05, left), (1 - left) * 360)


def draw_nell(ram: bytes, top: int, frame: int) -> None:
    x, y = hero_center(ram)
    if ram[at.MODE] == DYING:
        if hero_tile(ram, current_room(ram), x, y) == PIT:
            draw_falling(ram, x, y, top)
            return
        recolor(FLASH if frame // 3 % 2 else ())
        sprite("Nell hurt", x - 8, top + y - SPRITE_LIFT, False)
        pyxel.pal()
        return
    if ram[at.INVULNERABLE] and frame // 2 % 2:
        return
    draw_ghosts(ram, x, y, top)
    name, flipped = nell_look(ram)
    sprite("Nell hurt" if ram[at.KNOCK_TIMER] else name, x - 8, top + y - SPRITE_LIFT, flipped)
    if not ram[at.WISP_FLYING] and not ram[at.WISP_COOLDOWN]:
        ox, oy = ORBIT[frame // 4 % len(ORBIT)]
        sprite(f"Wisp {frame // 5 % 3 + 1}", x + ox - 4, top + y + oy - 4, False)


def draw_trail(ram: bytes, top: int, fire: bool) -> None:
    points = [*trail(ram), wisp_center(ram)]
    shades = FIRE_TRAIL if fire else COLD_TRAIL
    for index, ((x1, y1), (x2, y2)) in enumerate(zip(points, points[1:])):
        color = shades[index * len(shades) // len(points)]
        pyxel.line(x1, top + y1, x2, top + y2, color)
        if index >= len(points) // 2:
            pyxel.line(x1, top + y1 + 1, x2, top + y2 + 1, color)


def draw_landing(ram: bytes, top: int, frame: int) -> None:
    room = current_room(ram)
    x, y = wisp_center(ram)
    spot = settle(ram, room, x, y)
    if spot is None or hero_tile(ram, room, *spot) == PIT:
        pyxel.line(x - 4, top + y - 4, x + 4, top + y + 4, RED)
        pyxel.line(x - 4, top + y + 4, x + 4, top + y - 4, RED)
        return
    color = BONE if frame // 4 % 2 else CYAN
    sx, sy = spot[0] - LANDING_HALF, top + spot[1] - LANDING_HALF
    far = 2 * LANDING_HALF
    for cx, cy, dx, dy in ((sx, sy, 1, 1), (sx + far, sy, -1, 1), (sx, sy + far, 1, -1), (sx + far, sy + far, -1, -1)):
        pyxel.line(cx, cy, cx + dx * BRACKET, cy, color)
        pyxel.line(cx, cy, cx, cy + dy * BRACKET, color)


def draw_wisp(ram: bytes, top: int, frame: int) -> None:
    if not ram[at.WISP_FLYING]:
        return
    x, y = wisp_center(ram)
    fire = bool(ram[at.WISP_FIRE])
    glow(x, top + y, 14, ORANGE if fire else DEEP, WISP_GLOW)
    draw_trail(ram, top, fire)
    draw_landing(ram, top, frame)
    recolor(FIRE if fire else ())
    sprite(f"Wisp {frame // 3 % 3 + 1}", x - 4, top + y - 4, frame // 6 % 2 == 0)
    pyxel.pal()


def draw_moths(ram: bytes, top: int, frame: int) -> None:
    for base in living(ram):
        x, y = moth_center(ram, base)
        phase = ram[base + at.MOTH_PHASE]
        sprite("Moth open" if (phase + frame) // 5 % 2 else "Moth closed", x - 8, top + y - 6, False)


def draw_sparks(ram: bytes, top: int) -> None:
    for slot in range(at.SPARK_SLOTS):
        base = at.SPARKS + slot * at.EFFECT_SIZE
        timer = ram[base + at.EFFECT_TIMER]
        if not timer:
            continue
        kind = ram[base + at.EFFECT_VALUE]
        rise = (SPARK_FRAMES - timer) // 2 if kind == EMBER else 0
        name = SPARK_LOOKS[kind] + ("" if timer > SPARK_FRAMES // 2 else " fading")
        sprite(name, word(ram, base + at.EFFECT_X) - 4, top + ram[base + at.EFFECT_Y] - 4 - rise, False)


def draw_popups(ram: bytes, top: int) -> None:
    for slot in range(at.POPUP_SLOTS):
        base = at.POPUPS + slot * at.EFFECT_SIZE
        if ram[base + at.EFFECT_TIMER]:
            text = f"x{ram[base + at.EFFECT_VALUE]}"
            write_shadowed(
                FONT, word(ram, base + at.EFFECT_X) - 6, top + ram[base + at.EFFECT_Y] - 4, text, (GOLD, INK), 1
            )

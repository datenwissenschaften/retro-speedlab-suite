from collections.abc import Callable
from functools import partial

import pyxel

from retrospeedlab.games.caromfist import layout as at
from retrospeedlab.games.caromfist.codes import (
    AIR,
    BOSS_CHARGE,
    BOSS_DAZED,
    BOSS_WINDUP,
    BRUISER,
    CLACKER,
    CRATE,
    DECKHAND,
    DOWN,
    FLOORED,
    FLY,
    HOOKMAN,
    KICK,
    LAUNCH,
    PLAY,
    PUNCH,
    RECOVER,
    SPAWN,
    STAGGER,
    WINDUP,
    WRECKED,
)
from retrospeedlab.games.caromfist.draw import shadow, sprite, tinted
from retrospeedlab.games.caromfist.palette import BRASS, CORAL, INK, RUST, THEMES, WHITE
from retrospeedlab.games.caromfist.stage import at_boss, current_boss, theme
from retrospeedlab.games.shared.ram import Memory, word

Drawer = Callable[[], None]
NAMES = {DECKHAND: "Deckhand", HOOKMAN: "Hookman", CLACKER: "Clacker"}
BODY_HALF, BODY_HEIGHT = 10, 24
CRAB_HALF, CRAB_HEIGHT = 8, 12
FLIGHT_LIFT = 8
STEP_PIXELS = 6
SPIN_STEP = 45
QUARTER = 90
LYING_DROP = 6
BLINK = 4
BRUISER_HALF, BRUISER_HEIGHT = 14, 28
HULK_HALF, HULK_HEIGHT = 18, 20
STAR_RADIUS = 9
SPEED_LINES = 3
SNACK_BOB = 16


def hero_frame(ram: Memory) -> str:
    state = ram[at.HERO_STATE]
    if state == PUNCH:
        return "Tamsin jab" if ram[at.HERO_TIMER] < 7 else "Tamsin"
    if state == LAUNCH:
        return "Tamsin launch" if ram[at.HERO_TIMER] < 11 else "Tamsin jab"
    frames = {AIR: "Tamsin jump", KICK: "Tamsin kick", STAGGER: "Tamsin hurt"}
    if state in frames:
        return frames[state]
    return "Tamsin walk" if ram[at.STRIDE] // STEP_PIXELS % 2 else "Tamsin"


def draw_hero(ram: Memory, camera: int) -> None:
    x, y = word(ram, at.HERO_X) - camera, ram[at.HERO_Y]
    shadow(x, y, 14, INK)
    if ram[at.MODE] in (DOWN, WRECKED):
        sprite("Tamsin hurt", x - BODY_HALF, y - BODY_HALF - LYING_DROP, bool(ram[at.FACING]), QUARTER)
        return
    if ram[at.MODE] == PLAY and ram[at.INVULNERABLE] and ram[at.FRAME] % BLINK < BLINK // 2:
        return
    sprite(hero_frame(ram), x - BODY_HALF, y - ram[at.HERO_Z] - BODY_HEIGHT, bool(ram[at.FACING]), 0)


def foe_frame(kind: int, state: int, x: int) -> str:
    name = NAMES[kind]
    if state == WINDUP:
        return f"{name} windup"
    if state == RECOVER:
        return name if kind == CLACKER else f"{name} strike"
    return f"{name} walk" if state != FLOORED and x // STEP_PIXELS % 2 else name


def draw_foe(ram: Memory, base: int, camera: int) -> None:
    kind, state = ram[base + at.FOE_KIND], ram[base + at.FOE_STATE]
    x, y = word(ram, base + at.FOE_X), ram[base + at.FOE_Y]
    half, height = (CRAB_HALF, CRAB_HEIGHT) if kind == CLACKER else (BODY_HALF, BODY_HEIGHT)
    screen_x = x - camera
    shadow(screen_x, y, half + 4, INK)
    if state == SPAWN and ram[at.FRAME] % BLINK < BLINK // 2:
        return
    lift, turn = 0, 0
    if state == FLY:
        lift, turn = FLIGHT_LIFT, ram[base + at.FOE_FLIGHT] * SPIN_STEP % 360
    elif state == FLOORED:
        lift, turn = -(height - half) // 2, QUARTER
    flash = ram[base + at.FOE_FLASH] and ram[at.FRAME] % 2
    if flash:
        tinted(WHITE)
    elif state == WINDUP and ram[at.FRAME] % BLINK < BLINK // 2:
        tinted(CORAL)
    sprite(foe_frame(kind, state, x), screen_x - half, y - height - lift, bool(ram[base + at.FOE_FACING]), turn)
    pyxel.pal()


def stars(x: int, y: int, frame: int) -> None:
    for index in range(SPEED_LINES):
        angle = frame * 8 + index * 120
        pyxel.circ(x + int(pyxel.cos(angle) * STAR_RADIUS), y + int(pyxel.sin(angle) * 3), 1, BRASS)


def draw_boss(ram: Memory, camera: int) -> None:
    x, y = word(ram, at.BOSS_X) - camera, ram[at.BOSS_Y]
    state, frame = ram[at.BOSS_STATE], ram[at.FRAME]
    bruiser = current_boss(ram).body == BRUISER
    half, height = (BRUISER_HALF, BRUISER_HEIGHT) if bruiser else (HULK_HALF, HULK_HEIGHT)
    shadow(x, y, half * 2, INK)
    name = "Bruiser windup" if bruiser and state == BOSS_WINDUP else ("Bruiser" if bruiser else "Crabhulk")
    hop = 2 if state == BOSS_WINDUP and frame % BLINK < BLINK // 2 else 0
    if ram[at.BOSS_FLASH] and frame % 2:
        tinted(WHITE)
    elif state == BOSS_WINDUP and frame % BLINK < BLINK // 2:
        tinted(CORAL)
    else:
        pyxel.pal(RUST if bruiser else CORAL, THEMES[theme(ram)].boss_tint)
    sprite(name, x - half, y - height - hop, bool(ram[at.BOSS_FACING]), 0)
    pyxel.pal()
    if state == BOSS_CHARGE:
        trail = -1 if not ram[at.BOSS_FACING] else 1
        for line in range(SPEED_LINES):
            pyxel.line(x + trail * (half + 4), y - 6 - line * 7, x + trail * (half + 14), y - 6 - line * 7, WHITE)
    if state == BOSS_DAZED:
        stars(x, y - height - 4, frame)


def draw_cargo(ram: Memory, base: int, camera: int) -> None:
    x, y = word(ram, base + at.CARGO_X) - camera, ram[base + at.CARGO_Y]
    shadow(x, y, 18, INK)
    sprite("Crate" if ram[base + at.CARGO_KIND] == CRATE else "Ballast", x - 8, y - 14, False, 0)


def draw_snack(ram: Memory, camera: int) -> None:
    x, y = word(ram, at.SNACK_X) - camera, ram[at.SNACK_Y]
    bob = ram[at.FRAME] // SNACK_BOB % 2
    shadow(x, y, 10, INK)
    sprite("Fish", x - 6, y - 8 - bob, False, 0)


def drawers(ram: Memory, camera: int) -> list[tuple[int, int, Drawer]]:
    found: list[tuple[int, int, Drawer]] = [(ram[at.HERO_Y], 2, partial(draw_hero, ram, camera))]
    for slot in range(at.FOE_SLOTS):
        base = at.FOES + slot * at.FOE_SIZE
        if ram[base + at.FOE_KIND]:
            found.append((ram[base + at.FOE_Y], 1, partial(draw_foe, ram, base, camera)))
    for slot in range(at.CARGO_SLOTS):
        base = at.CARGO + slot * at.CARGO_SIZE
        if ram[base + at.CARGO_KIND]:
            found.append((ram[base + at.CARGO_Y], 0, partial(draw_cargo, ram, base, camera)))
    if at_boss(ram) and ram[at.BOSS_HP]:
        found.append((ram[at.BOSS_Y], 1, partial(draw_boss, ram, camera)))
    if ram[at.SNACK]:
        found.append((ram[at.SNACK_Y], 0, partial(draw_snack, ram, camera)))
    return found


def draw_actors(ram: Memory) -> None:
    camera = word(ram, at.CAMERA)
    for _, _, drawer in sorted(drawers(ram, camera), key=lambda item: (item[0], item[1])):
        drawer()

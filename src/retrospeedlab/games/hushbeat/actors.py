import math

import pyxel

from retrospeedlab.games.hushbeat import layout as at
from retrospeedlab.games.hushbeat.codes import CAUGHT, EAST, NORTH, SHADOW, SOUTH, WEST
from retrospeedlab.games.hushbeat.draw import cell_origin, faded, lerp, solid, sprite, sprite_rows
from retrospeedlab.games.hushbeat.grid import Room, Watchers
from retrospeedlab.games.hushbeat.heists import HEISTS
from retrospeedlab.games.hushbeat.palette import BONE, FOG, GOLD, INK, NIGHT, RED, SLATE
from retrospeedlab.games.hushbeat.rules import locked_cells, loot_bit
from retrospeedlab.games.hushbeat.stage import stage_heist
from retrospeedlab.games.hushbeat.themes import THEMES
from retrospeedlab.games.hushbeat.tuning import SLIDE_FRAMES, TILE
from retrospeedlab.games.shared.ram import Memory, word

FACING_SPRITES = {SOUTH: "down", NORTH: "up", EAST: "side", WEST: "side"}
HOP_HEIGHT = 4
DASH_HOP = 6
BOB_FRAMES = 3
PEEK_ROWS = 7
LANTERN_REACH = 7
GHOSTS = 3
CAGE_BARS = 4
LOOT_BOB = 2
SPIN_FRAMES = 10
STEPS_XY = ((1, 0), (-1, 0), (0, -1), (0, 1))


def slide(ram: Memory) -> float:
    return 1.0 - ram[at.MOVE_TIMER] / SLIDE_FRAMES


def bobbing(ram: Memory) -> int:
    return 1 if ram[at.BEAT_PHASE] < BOB_FRAMES else 0


def hero_spot(ram: Memory) -> tuple[int, int]:
    start, end = cell_origin(ram[at.HERO_FROM]), cell_origin(ram[at.HERO_CELL])
    progress = slide(ram)
    hop = DASH_HOP if ram[at.DASHED] else HOP_HEIGHT
    lift = round(math.sin(progress * math.pi) * hop) if ram[at.MOVE_TIMER] else -bobbing(ram)
    return lerp(start[0], end[0], progress), lerp(start[1], end[1], progress) - lift


def hero_sprite(ram: Memory) -> str:
    if ram[at.MODE] == CAUGHT:
        return "Juno caught"
    name = f"Juno {FACING_SPRITES[ram[at.HERO_FACING]]}"
    return f"{name} step" if ram[at.MOVE_TIMER] > SLIDE_FRAMES // 2 else name


def draw_hero(ram: Memory, room: Room) -> None:
    x, y = hero_spot(ram)
    mirrored = ram[at.HERO_FACING] == WEST
    name = hero_sprite(ram)
    if ram[at.MOVE_TIMER] and ram[at.DASHED]:
        start = cell_origin(ram[at.HERO_FROM])
        for ghost in range(1, GHOSTS + 1):
            faded(0.5 - ghost * 0.12)
            sprite(name, lerp(x, start[0], ghost / (GHOSTS + 1)), lerp(y, start[1], ghost / (GHOSTS + 1)), mirrored)
        solid()
    pyxel.elli(x + 3, y + TILE - 3, TILE - 6, 4, NIGHT)
    sprite(name, x, y, mirrored)
    cell = ram[at.HERO_CELL]
    if room.tiles[cell] == SHADOW and not ram[at.MOVE_TIMER]:
        sprite_rows(THEMES[stage_heist(ram)].shade, *cell_origin(cell), PEEK_ROWS)


def guard_spot(before: int, now: int, progress: float) -> tuple[int, int]:
    start, end = cell_origin(before), cell_origin(now)
    return lerp(start[0], end[0], progress), lerp(start[1], end[1], progress)


def draw_guard(spot: tuple[int, int], facing: int, walking: bool, bob: int) -> None:
    name = f"Guard {FACING_SPRITES[facing]}" + (" step" if walking else "")
    x, y = spot[0], spot[1] - bob
    pyxel.elli(x + 3, spot[1] + TILE - 3, TILE - 6, 4, NIGHT)
    sprite(name, x, y, facing == WEST)
    dx, dy = STEPS_XY[facing]
    pyxel.circ(x + 8 + dx * LANTERN_REACH, y + 10 + dy * 3, 2, GOLD)
    pyxel.pset(x + 8 + dx * LANTERN_REACH, y + 10 + dy * 3, BONE)


def draw_guards(ram: Memory, cast: Watchers, beat: int) -> None:
    progress = min(1.0, ram[at.BEAT_PHASE] / SLIDE_FRAMES) if beat else 1.0
    for patrol in cast.patrols:
        cell, facing = patrol.steps[beat % len(patrol.steps)]
        was, _ = patrol.steps[(beat - 1) % len(patrol.steps)] if beat else (cell, facing)
        walking = was != cell and progress < 1.0
        draw_guard(guard_spot(was, cell, progress), facing, walking, bobbing(ram))


def draw_telegraphs(ram: Memory, cast: Watchers, beat: int) -> None:
    if ram[at.BEAT_PHASE] * 2 < ram[at.BEAT_LENGTH]:
        return
    for patrol in cast.patrols:
        cell, _ = patrol.steps[beat % len(patrol.steps)]
        upcoming, facing = patrol.steps[(beat + 1) % len(patrol.steps)]
        if upcoming == cell:
            continue
        x, y = cell_origin(upcoming)
        dx, dy = STEPS_XY[facing]
        cx, cy = x + 8, y + 8
        pyxel.tri(
            cx + dx * 4,
            cy + dy * 4,
            cx - dy * 3 - dx * 2,
            cy + dx * 3 - dy * 2,
            cx + dy * 3 - dx * 2,
            cy - dx * 3 - dy * 2,
            SLATE,
        )


def draw_cameras(cast: Watchers, beat: int, skipped: frozenset[int]) -> None:
    for eye in cast.eyes:
        if eye.cell in skipped:
            continue
        x, y = cell_origin(eye.cell)
        pyxel.rect(x + 3, y + 8, 10, 8, SLATE)
        pyxel.rectb(x + 3, y + 8, 10, 8, NIGHT)
        pyxel.circ(x + 8, y + 7, 5, FOG)
        pyxel.circb(x + 8, y + 7, 5, NIGHT)
        dx, dy = STEPS_XY[eye.turns[beat % len(eye.turns)]]
        pyxel.circ(x + 8 + dx * 3, y + 7 + dy * 3, 2, INK)
        pyxel.pset(x + 8 + dx * 3, y + 7 + dy * 3, RED)


def loot_sprite(ram: Memory, room: Room, cell: int) -> str:
    if cell == room.prize:
        return HEISTS[stage_heist(ram)].prize
    if room.loot.index(cell) % 2:
        return "Gem"
    return "Coin edge" if ram[at.FRAME] // SPIN_FRAMES % 4 == 3 else "Coin"


def draw_loot(ram: Memory, room: Room) -> None:
    taken = word(ram, at.ROOM_LOOT)
    locked = locked_cells(room, taken)
    for cell in room.loot:
        if taken & loot_bit(room, cell):
            continue
        x, y = cell_origin(cell)
        pyxel.elli(x + 4, y + 12, 8, 3, NIGHT)
        sprite(loot_sprite(ram, room, cell), x, y - LOOT_BOB * bobbing(ram), False)
        if cell in locked:
            for bar in range(CAGE_BARS):
                pyxel.line(x + 2 + bar * 4, y - 2, x + 2 + bar * 4, y + TILE - 1, FOG)
            pyxel.line(x, y - 2, x + TILE - 1, y - 2, FOG)

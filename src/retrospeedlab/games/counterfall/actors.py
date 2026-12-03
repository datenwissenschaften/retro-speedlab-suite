import pyxel

from retrospeedlab.games.counterfall import layout as at
from retrospeedlab.games.counterfall.boss import boss_center, guarded, hits_taken
from retrospeedlab.games.counterfall.codes import BOLT, CHIME, DUST, DYING, EMBER, FINALE, SHARD, SPARK
from retrospeedlab.games.counterfall.cogs import cog_center
from retrospeedlab.games.counterfall.draw import glow, sprite
from retrospeedlab.games.counterfall.hazards import saw_center
from retrospeedlab.games.counterfall.palette import (
    BONE,
    CYAN,
    FOG,
    GOLD,
    INK,
    NIGHT,
    ORANGE,
    PINK,
    RED,
    RUST,
    SLATE,
    STEEL,
    TEAL,
)
from retrospeedlab.games.counterfall.solids import hero_pixel
from retrospeedlab.games.counterfall.tuning import (
    BALLAST,
    PARTICLE_SCALE,
    SAW_REACH,
    SLAM_SPEED,
    TILE,
    TRAIL_FRAMES,
)
from retrospeedlab.games.counterfall.world_map import current_room, in_boss_room
from retrospeedlab.games.shared.ram import signed_word, word

STRIDE_FRAMES = 5
KIT_SIDE, KIT_RISE = 2, 4
STRIDE_LOOKS = ("Kit stride", "Kit stand", "Kit pass", "Kit stand")
FALLING_TRAIL = (GOLD, ORANGE, RED, RUST)
RISING_TRAIL = (BONE, CYAN, TEAL, SLATE)
WHITE = tuple((color, BONE) for color in range(16))
SPARK_COLORS = {DUST: (FOG, STEEL), SPARK: (GOLD, ORANGE), SHARD: (CYAN, BONE), EMBER: (RED, ORANGE)}
SAW_TEETH = 8
TRACK_DOT = 4
BOSS_TEETH = 12
BOSS_RADIUS = 13


def silhouette(color: int) -> None:
    for source in range(16):
        pyxel.pal(source, color)


def draw_trail(ram: bytes, top: int) -> None:
    for slot in range(at.TRAIL_POINTS):
        base = at.TRAIL + slot * at.TRAIL_SIZE
        life = ram[base + at.TRAIL_LIFE]
        if not life:
            continue
        ramp = RISING_TRAIL if ram[base + at.TRAIL_GRAVITY] else FALLING_TRAIL
        silhouette(ramp[min(len(ramp) - 1, (TRAIL_FRAMES - life) * len(ramp) // TRAIL_FRAMES)])
        x, y = ram[base + at.TRAIL_X], ram[base + at.TRAIL_Y]
        rising = bool(ram[base + at.TRAIL_GRAVITY])
        sprite("Kit fall", x - KIT_SIDE, top + y - (0 if rising else KIT_RISE), False, rising, 0)
        pyxel.pal()


def kit_look(ram: bytes) -> str:
    if not ram[at.GROUNDED]:
        return "Kit fall"
    if ram[at.STRIDE]:
        return STRIDE_LOOKS[ram[at.STRIDE] // STRIDE_FRAMES % len(STRIDE_LOOKS)]
    return "Kit stand"


def draw_kit(ram: bytes, top: int, frame: int) -> None:
    if ram[at.MODE] == DYING:
        return
    x, y = hero_pixel(ram)
    if ram[at.AIRTIME] and ram[at.AIRTIME] < 3:
        glow(x + 3, top + y + 6, 9, RISING_TRAIL[0] if ram[at.GRAVITY] else FALLING_TRAIL[0], 0.35)
    rising = bool(ram[at.GRAVITY])
    sprite(kit_look(ram), x - KIT_SIDE, top + y - (0 if rising else KIT_RISE), bool(ram[at.FACING]), rising, 0)


def draw_ballast(ram: bytes, top: int) -> None:
    room = current_room(ram)
    for slot, (x, _) in enumerate(room.ballast):
        base = at.WEIGHTS + slot * at.WEIGHT_SIZE
        if not ram[base + at.WEIGHT_PRESENT]:
            continue
        y = top + signed_word(ram, base + at.WEIGHT_Y) // 16
        speed = signed_word(ram, base + at.WEIGHT_VY)
        if abs(speed) >= SLAM_SPEED:
            pyxel.dither(0.35)
            back = -1 if speed > 0 else 1
            pyxel.rect(x + 2, y + back * 10, BALLAST - 4, BALLAST, STEEL)
            pyxel.rect(x + 4, y + back * 20, BALLAST - 8, BALLAST, SLATE)
            pyxel.dither(1.0)
        hot = abs(speed) >= SLAM_SPEED
        sprite("Ballast hot" if hot else "Ballast", x, y, False, bool(ram[at.GRAVITY]), 0)


def draw_saws(ram: bytes, top: int, frame: int) -> None:
    clock = word(ram, at.ROOM_CLOCK)
    for saw in current_room(ram).saws:
        start = (saw.column * TILE, top + saw.row * TILE)
        end = ((saw.column + saw.columns) * TILE, top + (saw.row + saw.rows) * TILE)
        steps = max(abs(end[0] - start[0]), abs(end[1] - start[1])) // TRACK_DOT
        for index in range(steps + 1):
            px = start[0] + (end[0] - start[0]) * index // max(1, steps)
            py = start[1] + (end[1] - start[1]) * index // max(1, steps)
            pyxel.pset(px, py, SLATE)
        cx, cy = saw_center(saw, clock)
        draw_saw(cx, top + cy, frame)


def draw_saw(x: int, y: int, frame: int) -> None:
    glow(x, y, SAW_REACH + 5, RED, 0.2)
    for tooth in range(SAW_TEETH):
        angle = tooth * 360 / SAW_TEETH + frame * 12
        tip = (x + 7 * pyxel.cos(angle), y + 7 * pyxel.sin(angle))
        left = (x + 4 * pyxel.cos(angle - 20), y + 4 * pyxel.sin(angle - 20))
        right = (x + 4 * pyxel.cos(angle + 20), y + 4 * pyxel.sin(angle + 20))
        pyxel.tri(*left, *tip, *right, FOG)
    pyxel.circ(x, y, 5, STEEL)
    pyxel.circb(x, y, 5, BONE)
    pyxel.circ(x, y, 2, RED)
    pyxel.pset(x, y, BONE)


def draw_particles(ram: bytes, top: int, frame: int) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        base = at.PARTICLES + slot * at.PARTICLE_SIZE
        life = ram[base + at.PARTICLE_LIFE]
        if not life:
            continue
        kind = ram[base + at.PARTICLE_KIND]
        x = word(ram, base + at.PARTICLE_X) // PARTICLE_SCALE
        y = top + word(ram, base + at.PARTICLE_Y) // PARTICLE_SCALE
        if kind == CHIME:
            color = GOLD if (frame + slot) % 4 < 2 else BONE
            pyxel.pset(x, y, color)
            pyxel.pset(x - 1, y, color)
            pyxel.pset(x + 1, y, color)
            pyxel.pset(x, y - 1, color)
            pyxel.pset(x, y + 1, color)
        elif kind == BOLT:
            pyxel.rect(x - 1, y - 1, 3, 3, BONE if life % 4 < 2 else CYAN)
        else:
            colors = SPARK_COLORS[kind]
            size = 2 if life > 8 and kind in (EMBER, SHARD, DUST) else 1
            pyxel.rect(x, y, size, size, colors[life // 3 % 2])


def draw_cogs(ram: bytes, top: int, frame: int) -> None:
    if not in_boss_room(ram):
        return
    for slot in range(at.COG_SLOTS):
        if ram[at.COGS + slot * at.COG_SIZE + at.COG_ACTIVE]:
            x, y = cog_center(ram, slot)
            draw_saw(x, top + y, frame)


def draw_jaws(x: int, y: int, gape: int, color: int) -> None:
    for offset in range(-12, 13, 6):
        pyxel.tri(x + offset - 3, y - 2 - gape, x + offset + 3, y - 2 - gape, x + offset, y + 3 - gape, color)
        pyxel.tri(x + offset - 3, y + 2 + gape, x + offset + 3, y + 2 + gape, x + offset, y - 3 + gape, color)
    pyxel.rect(x - 15, y - 1, 30, 2, INK)


def draw_eye(ram: bytes, x: int, y: int, top: int, open_jaw: bool) -> None:
    kit_x, kit_y = hero_pixel(ram)
    look_x = max(-2, min(2, (kit_x - x) // 24))
    look_y = max(-2, min(2, (kit_y + top - y) // 24))
    pyxel.circ(x, y - 9, 4, BONE)
    if open_jaw:
        pyxel.circ(x + look_x, y - 9 + look_y, 2, RED if hits_taken(ram) < 3 else PINK)
    else:
        pyxel.rect(x - 4, y - 10, 9, 2, STEEL)
    pyxel.circb(x, y - 9, 4, NIGHT)


def draw_boss(ram: bytes, top: int, frame: int) -> None:
    if not in_boss_room(ram) or (not ram[at.BOSS_HP] and ram[at.MODE] != FINALE):
        return
    x, y = boss_center(ram)
    y += top
    open_jaw = not guarded(ram)
    if ram[at.BOSS_FLASH] and frame % 4 < 2:
        silhouette(BONE)
    glow(x, y, BOSS_RADIUS + 8, RED if open_jaw else STEEL, 0.18 + 0.06 * hits_taken(ram))
    spin = frame * (3 + hits_taken(ram))
    for tooth in range(BOSS_TEETH):
        angle = tooth * 360 / BOSS_TEETH + spin
        pyxel.circ(x + 15 * pyxel.cos(angle), y + 13 * pyxel.sin(angle), 3, RUST if open_jaw else STEEL)
    pyxel.elli(x - 19, y - 12, 38, 24, SLATE)
    pyxel.ellib(x - 19, y - 12, 38, 24, FOG if open_jaw else STEEL)
    gape = 3 + frame // 6 % 2 if open_jaw else 0
    draw_jaws(x, y, gape, BONE if open_jaw else FOG)
    draw_eye(ram, x, y, top, open_jaw)
    pyxel.pal()

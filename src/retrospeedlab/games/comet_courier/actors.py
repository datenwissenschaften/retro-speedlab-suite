import pyxel

from retrospeedlab.games.comet_courier import layout as at
from retrospeedlab.games.comet_courier.boss import STUNNED, WINDUP
from retrospeedlab.games.comet_courier.codes import BOOM, CHIP, DRONE, DUST, FLAME, ORB_FOE, STAR, TURRET, WALKER
from retrospeedlab.games.comet_courier.palette import CLEAR_KEY, WHITE
from retrospeedlab.games.comet_courier.sheet import FONT, spot
from retrospeedlab.games.comet_courier.stages import Stage
from retrospeedlab.games.comet_courier.terrain import gem_taken
from retrospeedlab.games.comet_courier.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, SPARK_FRAMES, TILE
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import word

FOE_FRAMES = {
    WALKER: ("Boltbug walk 1", "Boltbug walk 2"),
    DRONE: ("Hoverpuff 1", "Hoverpuff 2"),
    TURRET: ("Sparkpot", "Sparkpot firing"),
    ORB_FOE: ("Comet orb", "Comet orb glow"),
}
SPARK_FRAMES_BY_KIND = {
    DUST: ("Dust", "Dust fading"),
    STAR: ("Sparkle", "Sparkle fading"),
    BOOM: ("Burst", "Explosion", "Smoke"),
    FLAME: ("Flame", "Ember"),
    CHIP: ("Rock chips",),
}
MARGIN = 32
TURRET_WARNING = 88


def sprite(name: str, x: int, y: int, flip: bool) -> None:
    placement = spot(name)
    width = -placement.width if flip else placement.width
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, width, placement.height, CLEAR_KEY)


def on_screen(x: int, camera: int) -> bool:
    return -MARGIN < x - camera < SCREEN_WIDTH + MARGIN


def draw_gems(ram: bytes, stage: Stage, camera: int, frame: int) -> None:
    for index, gem in stage.gems.items():
        column, row = index % stage.width, index // stage.width
        x = column * TILE + 4
        if gem_taken(ram, gem) or not on_screen(x, camera):
            continue
        bob = (frame // 8 + column) % 4 == 0
        name = "Star shard glint" if (frame // 6 + column) % 10 == 0 else "Star shard"
        sprite(name, x - camera, PLAYFIELD_TOP + row * TILE + 4 - bob, False)


def draw_markers(ram: bytes, stage: Stage, camera: int, frame: int) -> None:
    if stage.checkpoint is not None:
        column, row = stage.checkpoint
        name = ("Checkpoint reached 1", "Checkpoint reached 2")[frame // 10 % 2] if ram[at.CHECKPOINT] else "Checkpoint"
        sprite(name, column * TILE - camera, PLAYFIELD_TOP + (row - 1) * TILE, False)
    if stage.goal is not None:
        column, row = stage.goal
        sprite("Mailbox goal", column * TILE - camera, PLAYFIELD_TOP + (row - 1) * TILE, False)


def foe_frame(ram: bytes, base: int, frame: int) -> str:
    kind = ram[base + at.ENEMY_KIND]
    if kind == ORB_FOE and ram[base + at.ENEMY_TIMER]:
        return "Comet orb used"
    if kind == TURRET:
        return FOE_FRAMES[kind][ram[base + at.ENEMY_TIMER] > TURRET_WARNING]
    return FOE_FRAMES[kind][frame // 8 % 2]


def draw_foes(ram: bytes, camera: int, frame: int) -> None:
    for base in range(at.ENEMIES, at.ENEMIES + at.ENEMY_SLOTS * at.ENEMY_SIZE, at.ENEMY_SIZE):
        x = word(ram, base + at.ENEMY_X)
        if not ram[base + at.ENEMY_KIND] or not on_screen(x, camera):
            continue
        flip = ram[base + at.ENEMY_KIND] in (WALKER, TURRET) and not ram[base + at.ENEMY_DIRECTION]
        sprite(foe_frame(ram, base, frame), x - camera, PLAYFIELD_TOP + ram[base + at.ENEMY_Y], flip)


def draw_boss(ram: bytes, stage: Stage, camera: int, frame: int) -> None:
    if stage.boss is None or (not ram[at.BOSS_HP] and frame % 4 < 2):
        return
    if ram[at.BOSS_INVULNERABLE] and frame % 4 < 2:
        return
    phase = ram[at.BOSS_PHASE]
    name = (
        "Ironmaw stunned"
        if phase == STUNNED or not ram[at.BOSS_HP]
        else ("Ironmaw stomp 1", "Ironmaw stomp 2")[frame // 10 % 2]
    )
    shake = (frame % 2) * 2 - 1 if phase == WINDUP else 0
    sprite(name, word(ram, at.BOSS_X) - camera + shake, PLAYFIELD_TOP + ram[at.BOSS_Y], False)


def draw_shots(ram: bytes, camera: int, frame: int) -> None:
    for base in range(at.SHOTS, at.SHOTS + at.SHOT_SLOTS * at.SHOT_SIZE, at.SHOT_SIZE):
        if ram[base + at.SHOT_ACTIVE]:
            name = ("Spark bolt", "Spark bolt flicker")[frame // 3 % 2]
            sprite(name, word(ram, base + at.SHOT_X) - camera, PLAYFIELD_TOP + ram[base + at.SHOT_Y], False)


def draw_sparks(ram: bytes, camera: int) -> None:
    for base in range(at.SPARKS, at.SPARKS + at.SPARK_SLOTS * at.EFFECT_SIZE, at.EFFECT_SIZE):
        timer, kind = ram[base + at.EFFECT_TIMER], ram[base + at.EFFECT_VALUE]
        if not timer or kind not in SPARK_FRAMES_BY_KIND:
            continue
        frames = SPARK_FRAMES_BY_KIND[kind]
        name = frames[min(len(frames) - 1, (SPARK_FRAMES - timer) * len(frames) // SPARK_FRAMES)]
        rise = (SPARK_FRAMES - timer) // 3 if kind in (FLAME, STAR) else 0
        sprite(name, word(ram, base + at.EFFECT_X) - camera, PLAYFIELD_TOP + ram[base + at.EFFECT_Y] - rise, False)


def draw_popups(ram: bytes, camera: int) -> None:
    for base in range(at.POPUPS, at.POPUPS + at.POPUP_SLOTS * at.EFFECT_SIZE, at.EFFECT_SIZE):
        if not ram[base + at.EFFECT_TIMER]:
            continue
        value = ram[base + at.EFFECT_VALUE]
        label = f"x{value}" if value > 1 else "+100"
        x = word(ram, base + at.EFFECT_X) - camera + 8 - text_width(label, 1) // 2
        write_shadowed(FONT, x, PLAYFIELD_TOP + ram[base + at.EFFECT_Y] - 8, label, (WHITE, 0), 1)

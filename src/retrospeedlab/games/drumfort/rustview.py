import pyxel

from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.codes import BRUTE, FERROX, HELMBUG, HOP, NIBBLER, REAR, SCUTTLER, SKIPPER
from retrospeedlab.games.drumfort.grid import GRID_RIGHT, LANE_HEIGHT, lane_foot, lane_top
from retrospeedlab.games.drumfort.palette import RUST
from retrospeedlab.games.drumfort.roster import foe_x, live_foes
from retrospeedlab.games.drumfort.sprites import blit, blit_foot, blit_foot_white
from retrospeedlab.games.drumfort.tuning import BOSS_HOP_FRAMES, HOP_FRAMES

NAMES = {
    NIBBLER: "Nibbler",
    SCUTTLER: "Scuttler",
    HELMBUG: "Helmbug",
    SKIPPER: "Skipper",
    BRUTE: "Brute",
    FERROX: "Ferrox",
}
HOP_HEIGHT = 18
BOSS_HOP_HEIGHT = 30
HELM_RISE = 9
HELM_SHIFT = -1
ARROW_X = GRID_RIGHT - 6
STRIDE = {SCUTTLER: 4, SKIPPER: 6}
STEADY_STRIDE = 8
TELEGRAPH_HALF = 30


def hop_foot(ram: bytes, base: int) -> int:
    boss = ram[base + at.FOE_KIND] == FERROX
    frames = BOSS_HOP_FRAMES if boss else HOP_FRAMES
    done = frames - ram[base + at.FOE_TIMER]
    start, end = lane_foot(ram[base + at.FOE_FROM]), lane_foot(ram[base + at.FOE_LANE])
    arc = (BOSS_HOP_HEIGHT if boss else HOP_HEIGHT) * 4 * done * (frames - done) // (frames * frames)
    return start + (end - start) * done // frames - arc


def foe_foot(ram: bytes, base: int) -> int:
    if ram[base + at.FOE_STATE] == HOP:
        return hop_foot(ram, base)
    return lane_foot(ram[base + at.FOE_LANE])


def foe_sprite(ram: bytes, base: int, frame: int) -> str:
    kind = ram[base + at.FOE_KIND]
    pace = STRIDE[kind] if kind in STRIDE else STEADY_STRIDE
    step = 2 if ram[base + at.FOE_STATE] == HOP else frame // pace % 2 + 1
    return f"{NAMES[kind]} {step}"


def draw_telegraph(ram: bytes, base: int, frame: int) -> None:
    if frame % 8 < 4:
        return
    target = ram[base + at.FOE_FROM]
    top = lane_top(target)
    pyxel.rectb(foe_x(ram, base) - TELEGRAPH_HALF, top + 1, TELEGRAPH_HALF * 2, LANE_HEIGHT - 2, RUST)
    blit("Arrow up" if target < ram[base + at.FOE_LANE] else "Arrow down", ARROW_X, top + LANE_HEIGHT // 2)


def draw_foe(ram: bytes, base: int, frame: int) -> None:
    kind = ram[base + at.FOE_KIND]
    x, foot = foe_x(ram, base), foe_foot(ram, base)
    if ram[base + at.FOE_STATE] == REAR:
        draw_telegraph(ram, base, frame)
        x += frame % 2 * 2 - 1
    name = foe_sprite(ram, base, frame)
    if ram[base + at.FOE_FLASH] and frame % 4 < 2:
        blit_foot_white(name, x, foot)
    else:
        blit_foot(name, x, foot)
    if kind == HELMBUG and ram[base + at.FOE_SHIELD]:
        blit_foot("Helm", x + HELM_SHIFT, foot - HELM_RISE)


def draw_foes(ram: bytes, frame: int) -> None:
    for base in sorted(live_foes(ram), key=lambda each: (foe_foot(ram, each), -foe_x(ram, each))):
        draw_foe(ram, base, frame)

import pyxel

from retrospeedlab.games.embercairn import layout as at
from retrospeedlab.games.embercairn.boss import RISE, RISE_FRAMES, WIND, boss_alive, boss_point
from retrospeedlab.games.embercairn.codes import CLEAR, DEFEAT
from retrospeedlab.games.embercairn.draw import faded, glow, shadow, solid, tinted
from retrospeedlab.games.embercairn.palette import BLOOD, BONE, DUSK, EMBER, FLAME, INK, MIST, SLATE
from retrospeedlab.games.embercairn.plans import Boss, NightPlan
from retrospeedlab.games.embercairn.sheet import FONT
from retrospeedlab.games.embercairn.themes import THEMES
from retrospeedlab.games.embercairn.tuning import ARENA_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import Memory

BAR_WIDTH, BAR_HEIGHT = 120, 4
BAR_TOP = ARENA_HEIGHT - 22
ANTLERS = ((-4, -16, -10, -26), (-10, -26, -15, -24), (-8, -21, -8, -29), (4, -16, 10, -26), (10, -26, 15, -24))
TIDE_LUMPS = ((-24, 4, 15), (24, 4, 15), (0, -8, 21), (-12, 8, 13), (12, 8, 13))
TIDE_EYES = (-24, -12, 0, 12, 24)
HEM = (-11, -6, -1, 4, 9)


def present(ram: Memory) -> bool:
    return boss_alive(ram) or (ram[at.MODE] in (CLEAR, DEFEAT) and bool(ram[at.BOSS_CALLED]))


def draw_gaunt(x: int, y: int, body: int, eyes: int, frame: int) -> None:
    pyxel.tri(x - 13, y + 11, x + 13, y + 11, x, y - 15, INK)
    pyxel.tri(x - 11, y + 10, x + 11, y + 10, x, y - 12, body)
    for offset in HEM:
        pyxel.tri(x + offset, y + 10, x + offset + 3, y + 10, x + offset + 1, y + 13 + (frame // 6 + offset) % 2, body)
    pyxel.line(x - 9, y - 1, x - 16, y + 5, INK)
    pyxel.line(x + 9, y - 1, x + 16, y + 5, INK)
    for x1, y1, x2, y2 in ANTLERS:
        pyxel.line(x + x1, y + y1, x + x2, y + y2, BONE)
        pyxel.line(x - x1, y + y1, x - x2, y + y2, BONE)
    pyxel.circ(x, y - 12, 6, INK)
    pyxel.circ(x, y - 12, 4, body)
    glow(x, y - 12, 6, eyes, 0.3)
    pyxel.rect(x - 3, y - 13, 2, 2, eyes)
    pyxel.rect(x + 2, y - 13, 2, 2, eyes)


def draw_tide(x: int, y: int, body: int, eyes: int, frame: int) -> None:
    for dx, dy, radius in TIDE_LUMPS:
        pyxel.circ(x + dx, y + dy, radius + 1, INK)
    for index, (dx, dy, radius) in enumerate(TIDE_LUMPS):
        wobble = (frame // 8 + index) % 2
        pyxel.circ(x + dx, y + dy - wobble, radius, body if index % 2 else SLATE)
    for index in range(8):
        fleck_y = y - 26 - (frame + index * 11) % 24
        pyxel.pset(x - 28 + index * 8, fleck_y, MIST)
    for offset in TIDE_EYES:
        lift = abs(offset) // 4
        pyxel.rect(x + offset - 1, y - 4 + lift, 3, 2, eyes)
    for tooth in range(-16, 17, 4):
        pyxel.tri(x + tooth - 2, y + 9, x + tooth + 2, y + 9, x + tooth, y + 13, BLOOD)


def boss_colors(ram: Memory, boss: Boss) -> tuple[int, int]:
    frame = ram[at.FRAME]
    if ram[at.MODE] in (CLEAR, DEFEAT) and frame % 2:
        tinted(FLAME)
    elif ram[at.BOSS_FLASH] and frame % 2:
        tinted(BONE)
    eyes = BLOOD if ram[at.BOSS_STATE] == WIND and frame // 3 % 2 else FLAME
    return (DUSK if boss.tide else SLATE), eyes


def draw_boss(ram: Memory, plan: NightPlan, top: int) -> None:
    if plan.boss is None or not present(ram):
        return
    x, y = boss_point(ram)
    frame = ram[at.FRAME]
    sink = ram[at.BOSS_TIMER] * 24 // RISE_FRAMES if ram[at.BOSS_STATE] == RISE and boss_alive(ram) else 0
    shake = (frame % 2 * 2 - 1) if ram[at.BOSS_STATE] == WIND else 0
    shadow(x, top + y + 14, 60 if plan.boss.tide else 28, INK)
    glow(x, top + y, 18, THEMES[plan.theme].accent, 0.08)
    body, eyes = boss_colors(ram, plan.boss)
    pyxel.clip(0, top, SCREEN_WIDTH, y + 24)
    if plan.boss.tide:
        draw_tide(x + shake, top + y + sink, body, eyes, frame)
    else:
        draw_gaunt(x + shake, top + y + sink, THEMES[plan.theme].shade, eyes, frame)
    pyxel.clip(0, top, SCREEN_WIDTH, ARENA_HEIGHT)
    pyxel.pal()


def draw_boss_bar(ram: Memory, plan: NightPlan, top: int) -> None:
    if plan.boss is None or not boss_alive(ram):
        return
    left = (SCREEN_WIDTH - BAR_WIDTH) // 2
    bar_top = top + BAR_TOP
    faded(0.8)
    pyxel.rect(left - 6, bar_top - 3, BAR_WIDTH + 12, BAR_HEIGHT + 17, INK)
    solid()
    name = plan.boss.name
    write_shadowed(FONT, (SCREEN_WIDTH - text_width(name, 1)) // 2, bar_top, name, (EMBER, INK), 1)
    pyxel.rect(left - 1, bar_top + 9, BAR_WIDTH + 2, BAR_HEIGHT + 2, INK)
    pyxel.rect(left, bar_top + 10, BAR_WIDTH, BAR_HEIGHT, DUSK)
    pyxel.rect(left, bar_top + 10, BAR_WIDTH * ram[at.BOSS_HP] // plan.boss.health, BAR_HEIGHT, BLOOD)

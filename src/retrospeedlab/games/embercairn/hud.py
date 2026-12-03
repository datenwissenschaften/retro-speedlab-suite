import pyxel

from retrospeedlab.games.embercairn import layout as at
from retrospeedlab.games.embercairn.codes import BOSS_BANNER, COLD_BANNER, NIGHT_BANNER, PLAY, QUOTA_BANNER
from retrospeedlab.games.embercairn.draw import faded, solid, sprite
from retrospeedlab.games.embercairn.embers import carry_cap
from retrospeedlab.games.embercairn.endless_run import quotas_banked
from retrospeedlab.games.embercairn.palette import BONE, DUSK, EMBER, FLAME, INK, MIST, SLATE
from retrospeedlab.games.embercairn.plans import NightPlan
from retrospeedlab.games.embercairn.sheet import FONT
from retrospeedlab.games.embercairn.stage import in_endless, night_plan
from retrospeedlab.games.embercairn.themes import THEMES
from retrospeedlab.games.embercairn.tuning import BANNER_FRAMES, CAIRN_COST, PLAYFIELD_TOP, SCREEN_WIDTH, WARMTH_LIMIT
from retrospeedlab.games.embercairn.upgrades import threshold
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_shadowed
from retrospeedlab.games.shared.ram import Memory, triple, word

ROW_ONE, ROW_TWO = 4, 17
LEFT_EDGE, RIGHT_EDGE = 6, 250
WARMTH_STEP = 9
CARRY_LEFT = LEFT_EDGE + WARMTH_LIMIT * WARMTH_STEP + 6
RANK_TOP = PLAYFIELD_TOP - 4
BANNER_HEIGHT = 30
LESSON_HIGH, LESSON_LOW = PLAYFIELD_TOP + 12, PLAYFIELD_TOP + 188
HERO_LOW = 104
SLIDE = 10
SLIDE_STEP = 26


def right_text(y: int, label: str, value: str, color: int) -> None:
    width = text_width(label, 1) + 4 + text_width(value, 1)
    write(FONT, RIGHT_EDGE - width, y, label, SLATE, 1)
    write(FONT, RIGHT_EDGE - text_width(value, 1), y, value, color, 1)


def draw_heading(ram: Memory, plan: NightPlan) -> None:
    accent = THEMES[plan.theme].accent
    if in_endless(ram):
        write(FONT, LEFT_EDGE, ROW_ONE, "ENDLESS", FLAME, 1)
        write(FONT, LEFT_EDGE + 50, ROW_ONE, f"QUOTA {quotas_banked(ram) + 1}", accent, 1)
        return
    write(FONT, LEFT_EDGE, ROW_ONE, f"{ram[at.NIGHT] + 1}", FLAME, 1)
    write(FONT, LEFT_EDGE + 10, ROW_ONE, plan.name, accent, 1)


def draw_warmth(ram: Memory) -> None:
    for index in range(ram[at.MAX_WARMTH]):
        sprite("Warmth" if index < ram[at.WARMTH] else "No warmth", LEFT_EDGE + index * WARMTH_STEP, ROW_TWO - 1, False)


def draw_carried(ram: Memory) -> None:
    full = ram[at.CARRIED] >= carry_cap(ram)
    sprite("Ember", CARRY_LEFT, ROW_TWO - 1, False)
    color = FLAME if full and ram[at.FRAME] // 8 % 2 else BONE
    write(FONT, CARRY_LEFT + 11, ROW_TWO, f"{ram[at.CARRIED]}/{carry_cap(ram)}", color, 1)
    if ram[at.DENY_TIMER] and ram[at.FRAME] // 4 % 2:
        write(FONT, CARRY_LEFT + 48, ROW_TWO, f"NEED {CAIRN_COST}", EMBER, 1)


def draw_banked(ram: Memory, plan: NightPlan) -> None:
    if not plan.quota:
        right_text(ROW_TWO, "BURN", "THE TIDE", EMBER)
    elif ram[at.BOSS_CALLED]:
        right_text(ROW_TWO, "BANKED", "BOSS!", EMBER)
    else:
        right_text(ROW_TWO, "BANKED", f"{word(ram, at.BANKED)}/{plan.quota}", FLAME)


def draw_rank(ram: Memory) -> None:
    rank, total = ram[at.RANK], word(ram, at.TOTAL)
    low = threshold(rank - 1) if rank else 0
    span = max(1, threshold(rank) - low)
    filled = SCREEN_WIDTH * max(0, min(span, total - low)) // span
    pyxel.rect(0, RANK_TOP, SCREEN_WIDTH, 2, DUSK)
    pyxel.rect(0, RANK_TOP, filled, 2, EMBER)


def draw_hud(ram: Memory) -> None:
    plan = night_plan(ram)
    pyxel.rect(0, 0, SCREEN_WIDTH, PLAYFIELD_TOP, INK)
    pyxel.line(0, PLAYFIELD_TOP - 1, SCREEN_WIDTH, PLAYFIELD_TOP - 1, THEMES[plan.theme].accent)
    draw_heading(ram, plan)
    right_text(ROW_ONE, "TIME", stopwatch(triple(ram, at.TIMER)), BONE)
    draw_warmth(ram)
    draw_carried(ram)
    draw_banked(ram, plan)
    draw_rank(ram)


def banner_offset(left: int) -> int:
    shown = BANNER_FRAMES - left
    if shown < SLIDE:
        return (SLIDE - shown) * SLIDE_STEP
    if left < SLIDE:
        return -(SLIDE - left) * SLIDE_STEP
    return 0


def banner_text(ram: Memory, plan: NightPlan) -> tuple[str, str]:
    kind = ram[at.BANNER_KIND]
    if kind == NIGHT_BANNER:
        tag = f"ENDLESS QUOTA {quotas_banked(ram) + 1}" if in_endless(ram) else f"NIGHT {ram[at.NIGHT] + 1}"
        return tag, plan.name
    if kind == BOSS_BANNER and plan.boss is not None:
        return ("THE QUOTA IS BANKED. SOMETHING STIRS" if plan.quota else "THE LAST DARK RISES"), plan.boss.name
    if kind == QUOTA_BANNER:
        return f"QUOTA {ram[at.BANNER_VALUE]} BANKED. THE WIND TURNS", plan.name
    if kind == COLD_BANNER:
        return "X LIGHTS A NEW ONE FOR FREE", "THE CAIRN WENT COLD"
    return "", ""


def draw_banner(ram: Memory) -> None:
    left = ram[at.BANNER]
    if not left:
        return
    plan = night_plan(ram)
    offset = banner_offset(left)
    hero_low = word(ram, at.HERO_Y) // 16 > HERO_LOW
    top = PLAYFIELD_TOP + (8 if hero_low else 208 - BANNER_HEIGHT - 32)
    small, big = banner_text(ram, plan)
    accent = THEMES[plan.theme].accent
    faded(0.75)
    pyxel.rect(offset, top, SCREEN_WIDTH, BANNER_HEIGHT, INK)
    solid()
    pyxel.line(offset, top, offset + SCREEN_WIDTH, top, accent)
    pyxel.line(offset, top + BANNER_HEIGHT - 1, offset + SCREEN_WIDTH, top + BANNER_HEIGHT - 1, accent)
    write_shadowed(FONT, offset + (SCREEN_WIDTH - text_width(small, 1)) // 2, top + 4, small, (MIST, INK), 1)
    write_shadowed(FONT, offset + (SCREEN_WIDTH - text_width(big, 2)) // 2, top + 13, big, (FLAME, INK), 2)


def lesson(ram: Memory) -> str:
    if not word(ram, at.KILLS):
        return "X: LIGHT A CAIRN   Z: DASH"
    return "CARRY THE EMBERS HOME TO THE HEARTH" if ram[at.CARRIED] and not word(ram, at.BANKED) else ""


def draw_lesson(ram: Memory) -> None:
    if ram[at.MODE] != PLAY or in_endless(ram) or ram[at.NIGHT] or ram[at.BANNER]:
        return
    text = lesson(ram)
    if text:
        draw_card(FONT, LESSON_HIGH if word(ram, at.HERO_Y) // 16 > HERO_LOW else LESSON_LOW, text, (BONE, INK))

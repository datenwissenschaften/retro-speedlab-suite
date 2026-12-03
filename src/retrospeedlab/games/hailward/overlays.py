import pyxel

from retrospeedlab.games.hailward import layout as at
from retrospeedlab.games.hailward.codes import FREEZE_BANNER, GUST_BANNER, HEART_BANNER, PLAY, READY_BANNER
from retrospeedlab.games.hailward.draw import centered
from retrospeedlab.games.hailward.palette import AMBER, EMBER, FOAM, GULL, ICE, INK, LAMP, MIST
from retrospeedlab.games.hailward.sheet import FONT
from retrospeedlab.games.hailward.stage import current_wave, in_endless
from retrospeedlab.games.hailward.tuning import CHARGE_FULL, FINALE_FRAMES, HORIZON, SCREEN_WIDTH
from retrospeedlab.games.hailward.waves import WAVES, Wave
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word

CENTER = SCREEN_WIDTH // 2
CARD_TOP, CARD_HEIGHT = 58, 76
BANNER_Y = 222
SWING_LESSON = "UP AND DOWN SWING THE BEAM ONTO A BOAT"
FOCUS_LESSON = "HOLD X TO FOCUS IT AND MELT THE HAIL"
FLASH_LESSON = "THE METER IS FULL. Z FLASHES THE LAMP"
FOCUS_TAUGHT = 6
DAWN_BANDS, DAWN_STEP = 5, 14
SUN_X = 184
FINALE_TEXT = 0.2
BANNERS = {
    HEART_BANNER: ("ITS HEART IS BARE", ICE),
    READY_BANNER: ("FLASH READY: PRESS Z", LAMP),
    FREEZE_BANNER: ("IT FREEZES OVER AGAIN", ICE),
}


def veil(top: int, height: int) -> None:
    pyxel.dither(0.75)
    pyxel.rect(0, top, SCREEN_WIDTH, height, INK)
    pyxel.dither(1.0)
    pyxel.line(0, top, SCREEN_WIDTH, top, AMBER)
    pyxel.line(0, top + height - 1, SCREEN_WIDTH, top + height - 1, AMBER)


def goal_line(wave: Wave) -> str:
    return "MELT ITS HEART" if wave.piece.crown else f"BRING {wave.fleet.quota} BOATS HOME"


def heading(ram: Memory) -> str:
    if in_endless(ram):
        return "ENDLESS"
    if ram[at.WAVE] == len(WAVES) - 1:
        return "LAST NIGHT OF THE STORM"
    return f"NIGHT {ram[at.WAVE] + 1} OF {len(WAVES)}"


def draw_intro(ram: Memory) -> None:
    wave = current_wave(ram)
    veil(CARD_TOP, CARD_HEIGHT)
    centered(CENTER, CARD_TOP + 8, heading(ram), AMBER, 1)
    centered(CENTER, CARD_TOP + 20, wave.name, FOAM, 2)
    centered(CENTER, CARD_TOP + 40, wave.line, MIST, 1)
    centered(CENTER, CARD_TOP + 54, goal_line(wave), LAMP, 1)
    if ram[at.RETRIES] and not in_endless(ram):
        centered(CENTER, CARD_TOP + CARD_HEIGHT + 6, f"RELIT {ram[at.RETRIES]} TIMES", GULL, 1)


def draw_clear(ram: Memory) -> None:
    veil(CARD_TOP + 10, 44)
    centered(CENTER, CARD_TOP + 18, "ALL HANDS HOME", LAMP, 2)
    centered(CENTER, CARD_TOP + 40, f"SPLIT {stopwatch(triple(ram, at.SPLIT))}", MIST, 1)


def draw_lost(ram: Memory) -> None:
    veil(CARD_TOP + 10, 44)
    centered(CENTER, CARD_TOP + 18, "THE VILLAGE IS DARK", EMBER, 2)
    centered(CENTER, CARD_TOP + 40, "RELIGHT THE WICKS. AGAIN." if not in_endless(ram) else "", MIST, 1)


def draw_finale(ram: Memory) -> None:
    rise = (FINALE_FRAMES - ram[at.MODE_TIMER]) / FINALE_FRAMES
    for band in range(DAWN_BANDS):
        pyxel.dither(rise * (DAWN_BANDS - band) / (DAWN_BANDS * 2))
        pyxel.rect(0, HORIZON - DAWN_STEP * (band + 1), SCREEN_WIDTH, DAWN_STEP, AMBER if band < 2 else EMBER)
    pyxel.dither(1.0)
    pyxel.circ(SUN_X, HORIZON, 2 + int(12 * rise), LAMP)
    if rise > FINALE_TEXT:
        veil(CARD_TOP + 10, 30)
        centered(CENTER, CARD_TOP + 18, "THE CROWN BREAKS", LAMP, 2)


def banner_text(ram: Memory) -> tuple[str, int]:
    kind = ram[at.BANNER_KIND]
    if kind == GUST_BANNER:
        return ("WIND FROM THE WEST" if ram[at.BANNER_VALUE] else "WIND FROM THE EAST"), FOAM
    return BANNERS[kind]


def lesson(ram: Memory) -> str | None:
    if in_endless(ram) or ram[at.WAVE] or ram[at.MODE] != PLAY:
        return None
    if not ram[at.HOME]:
        return SWING_LESSON
    if word(ram, at.MELTED) < FOCUS_TAUGHT:
        return FOCUS_LESSON
    return FLASH_LESSON if ram[at.CHARGE] >= CHARGE_FULL else None


def draw_banner(ram: Memory) -> None:
    taught = lesson(ram)
    if taught is not None:
        draw_card(FONT, BANNER_Y, taught, (INK, LAMP))
        return
    if not ram[at.BANNER] or ram[at.BANNER_KIND] not in (*BANNERS, GUST_BANNER):
        return
    text, color = banner_text(ram)
    pyxel.dither(0.6)
    pyxel.rect(0, BANNER_Y - 3, SCREEN_WIDTH, 13, INK)
    pyxel.dither(1.0)
    centered(CENTER, BANNER_Y, text, color if ram[at.BANNER] > 20 or ram[at.FRAME] % 4 < 2 else GULL, 1)

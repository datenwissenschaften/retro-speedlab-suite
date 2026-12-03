import pyxel

from retrospeedlab.games.cinderhook.palette import DUSK, GOLD, INK, ORANGE, RED, SLATE, WOOD
from retrospeedlab.games.cinderhook.sheet import BACKDROP_BANK
from retrospeedlab.games.cinderhook.themes import Theme
from retrospeedlab.games.cinderhook.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT

LAYER_HEIGHT = 112
FAR_TOP, NEAR_TOP = 0, LAYER_HEIGHT
FAR_BODY, FAR_WINDOW, NEAR_BODY, NEAR_WINDOW = SLATE, GOLD, DUSK, ORANGE
FAR_DEPTH, NEAR_DEPTH, LANTERN_DEPTH = 6, 3, 10
FAR_SCREEN_Y, NEAR_SCREEN_Y = 56, 116
DITHER_STEPS = (0.25, 0.5, 0.75)
SEED = 0x5EED
STARS = 46
SKY_LANTERNS = 7
MOON_X, MOON_Y, MOON_RADIUS = 206, 30, 11
RAIN_DROPS = 40


def rolls(seed: int, count: int) -> list[int]:
    values: list[int] = []
    for _ in range(count):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        values.append(seed >> 16)
    return values


def house(image: pyxel.Image, x: int, width: int, top: int, colors: tuple[int, int], roll: int) -> None:
    body, window = colors
    image.rect(x, top, width, LAYER_HEIGHT, body)
    peak = width // 2
    image.tri(x - 1, top, x + width, top, x + peak, top - peak // 2 - roll % 4, body)
    if roll % 3 == 0:
        image.rect(x + width - 5, top - peak // 2 - 4, 3, peak // 2 + 4, body)
    if roll % 5 == 0:
        image.rect(x + peak - 1, top - peak - 10, 2, 10, body)
    for row in range(top + 4, top + LAYER_HEIGHT, 7):
        for column in range(x + 2, x + width - 3, 5):
            if (row * 73856093 ^ column * 19349663 ^ roll) % 7 == 0:
                image.rect(column, row, 2, 3, window)


def skyline(image: pyxel.Image, layer_top: int, colors: tuple[int, int], heights: tuple[int, int], seed: int) -> None:
    x = 0
    values = iter(rolls(seed, 64))
    while x < SCREEN_WIDTH:
        roll = next(values)
        width = 12 + roll % 18
        top = layer_top + heights[0] + roll % heights[1]
        house(image, x, min(width, SCREEN_WIDTH - x), top, colors, roll)
        x += width
    image.rect(0, layer_top + LAYER_HEIGHT, SCREEN_WIDTH, LAYER_HEIGHT, INK)


def install_backdrop() -> None:
    image = pyxel.images[BACKDROP_BANK]
    image.cls(INK)
    skyline(image, FAR_TOP, (FAR_BODY, FAR_WINDOW), (30, 40), SEED)
    skyline(image, NEAR_TOP, (NEAR_BODY, NEAR_WINDOW), (44, 36), SEED * 3)


def gradient(colors: tuple[int, ...]) -> None:
    band = VIEW_HEIGHT // len(colors) + 1
    for index, color in enumerate(colors):
        top = PLAYFIELD_TOP + index * band
        pyxel.rect(0, top, SCREEN_WIDTH, band, color)
        if index + 1 == len(colors):
            continue
        for step, alpha in enumerate(DITHER_STEPS):
            pyxel.dither(alpha)
            pyxel.rect(0, top + band - 3 * (len(DITHER_STEPS) - step), SCREEN_WIDTH, 3, colors[index + 1])
        pyxel.dither(1.0)


def stars(frame: int) -> None:
    for index, roll in enumerate(rolls(SEED * 5, STARS)):
        if (frame // 8 + index) % 11 == 0:
            continue
        pyxel.pset(roll % SCREEN_WIDTH, PLAYFIELD_TOP + roll // SCREEN_WIDTH % 90, GOLD if index % 5 else WOOD)


def moon(color: int) -> None:
    pyxel.dither(0.25)
    pyxel.circ(MOON_X, PLAYFIELD_TOP + MOON_Y, MOON_RADIUS + 6, color)
    pyxel.dither(1.0)
    pyxel.circ(MOON_X, PLAYFIELD_TOP + MOON_Y, MOON_RADIUS, color)
    pyxel.circ(MOON_X - 4, PLAYFIELD_TOP + MOON_Y - 3, 2, SLATE)
    pyxel.circ(MOON_X + 3, PLAYFIELD_TOP + MOON_Y + 4, 1, SLATE)


def layer(source_top: int, screen_y: int, shift: int, recolor: tuple[tuple[int, int], ...]) -> None:
    for source, target in recolor:
        pyxel.pal(source, target)
    offset = -(shift % SCREEN_WIDTH)
    for x in (offset, offset + SCREEN_WIDTH):
        pyxel.blt(x, PLAYFIELD_TOP + screen_y, BACKDROP_BANK, 0, source_top, SCREEN_WIDTH, LAYER_HEIGHT, INK)
    pyxel.pal()


def sky_lanterns(camera: int, frame: int) -> None:
    for index, roll in enumerate(rolls(SEED * 7, SKY_LANTERNS)):
        rise = (frame // 2 + roll) % (VIEW_HEIGHT + 40)
        x = (roll * 3 - camera // LANTERN_DEPTH + (rise // 16) % 3) % SCREEN_WIDTH
        y = PLAYFIELD_TOP + VIEW_HEIGHT - rise
        pyxel.dither(0.5)
        pyxel.circ(x + 1, y + 2, 3, ORANGE)
        pyxel.dither(1.0)
        pyxel.rect(x, y, 3, 4, RED if index % 2 else ORANGE)
        pyxel.pset(x + 1, y + 1, GOLD)


def rain(frame: int, color: int) -> None:
    for roll in rolls(SEED * 11, RAIN_DROPS):
        x = (roll + frame * 2) % SCREEN_WIDTH
        y = PLAYFIELD_TOP + (roll // 7 + frame * 6) % VIEW_HEIGHT
        pyxel.line(x, y, x - 2, y + 5, color)


def draw_sky(theme: Theme, frame: int) -> None:
    gradient(theme.sky)
    stars(frame)


def draw_town(theme: Theme, camera: int, frame: int) -> None:
    sky_lanterns(camera, frame)
    layer(FAR_TOP, FAR_SCREEN_Y, camera // FAR_DEPTH, ((FAR_BODY, theme.far), (FAR_WINDOW, theme.lights)))
    layer(NEAR_TOP, NEAR_SCREEN_Y, camera // NEAR_DEPTH, ((NEAR_BODY, theme.near), (NEAR_WINDOW, theme.lights)))


def draw_rain(theme: Theme, frame: int) -> None:
    if not theme.rain:
        return
    pyxel.dither(0.5)
    rain(frame, SLATE)
    pyxel.dither(1.0)


def draw_backdrop(theme: Theme, camera: int, frame: int) -> None:
    draw_sky(theme, frame)
    moon(theme.moon)
    draw_town(theme, camera, frame)

import pyxel

from retrospeedlab.games.comet_courier.palette import GREEN, WHITE
from retrospeedlab.games.comet_courier.sheet import BACKDROP_BANK
from retrospeedlab.games.comet_courier.themes import FAR_BODY, FAR_WINDOW, NEAR_BODY, NEAR_WINDOW, Theme
from retrospeedlab.games.comet_courier.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT

LAYER_HEIGHT = 112
FAR_TOP, NEAR_TOP = 0, LAYER_HEIGHT
CLOUD_TOP, CLOUD_HEIGHT = 2 * LAYER_HEIGHT, 32
CLOUD_BASE = WHITE
FAR_DEPTH, NEAR_DEPTH, CLOUD_DEPTH, SUN_DEPTH = 4, 2, 8, 32
CLOUD_SCREEN_Y = 24
SUN_X, SUN_RADIUS, GLOW_RADIUS = 196, 13, 18
DITHER_STEPS = (0.25, 0.5, 0.75)
DITHER_HEIGHT = 4
TRANSPARENT = GREEN
SEED = 0x2F17
STAR_COUNT = 40
LIGHTNING_PERIOD = 180
LIGHTNING_FRAMES = (0, 1, 4)


def rolls(seed: int, count: int) -> list[int]:
    values: list[int] = []
    for _ in range(count):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        values.append(seed >> 16)
    return values


def building(image: pyxel.Image, x: int, width: int, top: int, colors: tuple[int, int], roll: int) -> None:
    body, window = colors
    image.rect(x, top, width, LAYER_HEIGHT * 2, body)
    image.rect(x + width // 2 - 1, top - 4 - roll % 6, 2, 4 + roll % 6, body)
    for row in range(top + 4, top + LAYER_HEIGHT, 6):
        for column in range(x + 2, x + width - 3, 4):
            if (row * 7 + column * 13 + roll) % 5 == 0:
                image.rect(column, row, 2, 3, window)


def skyline(image: pyxel.Image, layer_top: int, colors: tuple[int, int], heights: tuple[int, int], seed: int) -> None:
    x = 0
    values = iter(rolls(seed, 64))
    while x < SCREEN_WIDTH:
        roll = next(values)
        width = 14 + roll % 20
        top = layer_top + heights[0] + roll % heights[1]
        building(image, x, min(width, SCREEN_WIDTH - x), top, colors, roll)
        x += width + roll % 3
    image.rect(0, layer_top + LAYER_HEIGHT, SCREEN_WIDTH, LAYER_HEIGHT, TRANSPARENT)


def cloud_bank(image: pyxel.Image) -> None:
    image.rect(0, CLOUD_TOP, SCREEN_WIDTH, CLOUD_HEIGHT, TRANSPARENT)
    for index, roll in enumerate(rolls(SEED * 7, 9)):
        x = index * 29 + roll % 12
        width = min(26 + roll % 30, SCREEN_WIDTH - x - 1)
        image.elli(x, CLOUD_TOP + 8 + roll % 10, width, 8 + roll % 6, CLOUD_BASE)
        image.elli(x + width // 4, CLOUD_TOP + 4 + roll % 8, width // 2, 8, CLOUD_BASE)


def install_backdrop() -> None:
    image = pyxel.images[BACKDROP_BANK]
    image.cls(TRANSPARENT)
    skyline(image, FAR_TOP, (FAR_BODY, FAR_WINDOW), (24, 56), SEED)
    skyline(image, NEAR_TOP, (NEAR_BODY, NEAR_WINDOW), (52, 44), SEED * 3)
    cloud_bank(image)


def gradient(colors: tuple[int, ...], flash: bool) -> None:
    band_height = VIEW_HEIGHT // len(colors) + 1
    for index, color in enumerate(colors):
        top = PLAYFIELD_TOP + index * band_height
        pyxel.rect(0, top, SCREEN_WIDTH, band_height, WHITE if flash and index < 2 else color)
        if index + 1 == len(colors):
            continue
        for step, alpha in enumerate(DITHER_STEPS):
            pyxel.dither(alpha)
            bottom = top + band_height - DITHER_HEIGHT * (len(DITHER_STEPS) - step)
            pyxel.rect(0, bottom, SCREEN_WIDTH, DITHER_HEIGHT, colors[index + 1])
        pyxel.dither(1.0)


def stars(theme: Theme, frame: int) -> None:
    for star, roll in enumerate(rolls(SEED, STAR_COUNT)):
        twinkle = (frame // 8 + star) % 11 == 0
        pyxel.pset(roll % SCREEN_WIDTH, PLAYFIELD_TOP + (roll // 7) % 90, theme.far[1] if twinkle else WHITE)


def sun(theme: Theme, camera: int) -> None:
    if theme.sun is None:
        return
    color, glow, y = theme.sun
    x = SUN_X - camera // SUN_DEPTH % SCREEN_WIDTH
    pyxel.dither(0.5)
    pyxel.circ(x, PLAYFIELD_TOP + y, GLOW_RADIUS, glow)
    pyxel.dither(1.0)
    pyxel.circ(x, PLAYFIELD_TOP + y, SUN_RADIUS, color)


def clouds(theme: Theme, camera: int, frame: int) -> None:
    if theme.clouds is None:
        return
    pyxel.pal(CLOUD_BASE, theme.clouds)
    offset = (camera // CLOUD_DEPTH + frame // 4) % SCREEN_WIDTH
    for x in (-offset, SCREEN_WIDTH - offset):
        pyxel.blt(
            x, PLAYFIELD_TOP + CLOUD_SCREEN_Y, BACKDROP_BANK, 0, CLOUD_TOP, SCREEN_WIDTH, CLOUD_HEIGHT, TRANSPARENT
        )
    pyxel.pal()


def sky(theme: Theme, camera: int, frame: int) -> None:
    gradient(theme.sky, theme.lightning and frame % LIGHTNING_PERIOD in LIGHTNING_FRAMES)
    if theme.stars:
        stars(theme, frame)
    sun(theme, camera)
    clouds(theme, camera, frame)


def layer(theme: Theme, camera: int, depth: int, top: int, colors: tuple[tuple[int, int], ...]) -> None:
    for source, target in colors:
        pyxel.pal(source, target)
    offset = (camera // depth) % SCREEN_WIDTH
    screen_top = PLAYFIELD_TOP + VIEW_HEIGHT - LAYER_HEIGHT
    for x in (-offset, SCREEN_WIDTH - offset):
        pyxel.blt(x, screen_top, BACKDROP_BANK, 0, top, SCREEN_WIDTH, LAYER_HEIGHT, TRANSPARENT)
    pyxel.pal()


def draw_backdrop(theme: Theme, camera: int, frame: int) -> None:
    sky(theme, camera, frame)
    colors = theme.backdrop_colors()
    layer(theme, camera, FAR_DEPTH, FAR_TOP, colors)
    layer(theme, camera, NEAR_DEPTH, NEAR_TOP, colors)

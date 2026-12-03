from dataclasses import dataclass

Rows = tuple[str, ...]
FLAT_POWER = 3
ROUND_POWER = 2
SHADE_BELOW = 0.5
DARK_EDGE = 0.74
LIGHT_EDGE = 0.7
LIGHT_TOP = 0.8
SHINE_LEFT, SHINE_RIGHT = -0.66, -0.36
SHINE_TOP, SHINE_BOTTOM = -0.82, -0.5
NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))


@dataclass(slots=True, frozen=True)
class Skin:
    outline: str
    dark: str
    body: str
    light: str
    shine: str


@dataclass(slots=True, frozen=True)
class Face:
    eye_width: int
    eye_height: int
    look: int
    mouth: str


JELLY_SKIN = Skin("k", "t", "j", "i", "w")
ROYAL_SKIN = Skin("k", "d", "p", "p", "w")


def inside(x: int, y: int, width: int, height: int, canvas: tuple[int, int]) -> bool:
    center_x, bottom = canvas[0] / 2, canvas[1]
    center_y = bottom - height / 2
    across = abs(x + 0.5 - center_x) / (width / 2)
    down = (y + 0.5 - center_y) / (height / 2)
    power = FLAT_POWER if down > 0 else ROUND_POWER
    return across**power + abs(down) ** power <= 1


def body_pixel(x: int, y: int, width: int, height: int, canvas: tuple[int, int], skin: Skin) -> str:
    center_x, center_y = canvas[0] / 2, canvas[1] - height / 2
    across = (x + 0.5 - center_x) / (width / 2)
    down = (y + 0.5 - center_y) / (height / 2)
    if SHINE_LEFT < across < SHINE_RIGHT and SHINE_TOP < down < SHINE_BOTTOM:
        return skin.shine
    if down > SHADE_BELOW or across > DARK_EDGE:
        return skin.dark
    if across < -LIGHT_EDGE or down < -LIGHT_TOP:
        return skin.light
    return skin.body


def body(width: int, height: int, canvas: tuple[int, int], skin: Skin) -> list[list[str]]:
    canvas_width, canvas_height = canvas
    grid = [["."] * canvas_width for _ in range(canvas_height)]
    for y in range(canvas_height):
        for x in range(canvas_width):
            if inside(x, y, width, height, canvas):
                grid[y][x] = body_pixel(x, y, width, height, canvas, skin)
    for y in range(canvas_height):
        for x in range(canvas_width):
            if grid[y][x] == "." or grid[y][x] == skin.outline:
                continue
            edge = any(
                not (0 <= x + dx < canvas_width and 0 <= y + dy < canvas_height) or grid[y + dy][x + dx] == "."
                for dx, dy in NEIGHBOURS
            )
            if edge:
                grid[y][x] = skin.outline
    return grid


def paint(grid: list[list[str]], x: int, y: int, pixel: str) -> None:
    if 0 <= y < len(grid) and 0 <= x < len(grid[0]):
        grid[y][x] = pixel


def eyes(grid: list[list[str]], width: int, height: int, face: Face) -> None:
    canvas_width, canvas_height = len(grid[0]), len(grid)
    top = canvas_height - height + height * 3 // 10
    spread = max(2, width // 5)
    for center in (canvas_width // 2 - spread, canvas_width // 2 + spread - 1):
        for dx in range(face.eye_width):
            for dy in range(face.eye_height):
                paint(grid, center - face.eye_width // 2 + dx + face.look, top + dy, "w")
        if face.mouth == "hurt":
            paint(grid, center + face.look, top + face.eye_height // 2, "k")
            continue
        paint(grid, center + face.look + (face.look > 0), top + face.eye_height - 1, "k")
        if face.eye_height > 2:
            paint(grid, center + face.look + (face.look > 0), top + face.eye_height - 2, "k")


def mouth(grid: list[list[str]], width: int, height: int, face: Face) -> None:
    canvas_width, canvas_height = len(grid[0]), len(grid)
    y = canvas_height - height + height * 3 // 10 + face.eye_height + 1
    center = canvas_width // 2 + face.look
    if face.mouth == "smile":
        for dx in (-1, 0):
            paint(grid, center + dx, y, "k")
    elif face.mouth == "open":
        half = max(1, width // 6)
        for dx in range(-half, half):
            paint(grid, center + dx, y, "k")
            paint(grid, center + dx, y + 1, "r")
            paint(grid, center + dx, y + 2, "k")
    elif face.mouth == "hurt":
        for dx in (-1, 0, 1):
            paint(grid, center + dx, y + (dx == 0), "k")


def blob(width: int, height: int, canvas: tuple[int, int], skin: Skin, face: Face) -> Rows:
    grid = body(width, height, canvas, skin)
    eyes(grid, width, height, face)
    mouth(grid, width, height, face)
    return tuple("".join(row) for row in grid)

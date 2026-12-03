import pyxel

TITLE = "Walk"
VERSION = "1.0.0"
RAM_SIZE = 2048
SPRITES = {"dot": (0, 0, 0, 4, 4)}
X, WON, CHEER = 0, 1, 2
LEFT, RIGHT = 6, 7
START_X = 16
GOAL_X = 200
LEVEL_WIDTH = 64
DOT_Y = 120
DOT_SIZE = 4
HEIGHT = 240
SKY, GOAL = 1, 11
CHEER_SOUND, THEME_SOUND, THEME_MUSIC = 0, 1, 0
THEMES = {"current": "T120 L4 C E G E", "march": "T120 L4 G E C E"}
TAKES = tuple(THEMES)


def reset(ram: bytearray, unlocked: bool) -> None:
    ram[X] = START_X
    ram[WON] = 0
    ram[CHEER] = 0


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    ram[CHEER] = 0
    if ram[WON]:
        return
    ram[X] = max(0, min(GOAL_X, ram[X] + buttons[RIGHT] - buttons[LEFT]))
    ram[WON] = ram[CHEER] = ram[X] == GOAL_X


def level(ram: bytes) -> int:
    return ram[X] // LEVEL_WIDTH


def won(ram: bytes) -> bool:
    return bool(ram[WON])


def endless(ram: bytes) -> bool:
    return False


def hero(ram: bytes) -> tuple[int, int, int] | None:
    return 0, ram[X] + DOT_SIZE // 2, DOT_Y + DOT_SIZE // 2


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return False


def draw(ram: bytes) -> None:
    pyxel.cls(SKY)
    pyxel.rect(GOAL_X, 0, DOT_SIZE, HEIGHT, GOAL)
    pyxel.blt(ram[X], DOT_Y, *SPRITES["dot"], 0)


def load_assets() -> None:
    pyxel.images[0].set(0, 0, ["0770", "7777", "7777", "0770"])
    pyxel.sounds[CHEER_SOUND].set("c3e3g3c4", "p", "7", "n", 10)
    load_take(TAKES[0])


def load_take(take: str) -> None:
    pyxel.sounds[THEME_SOUND].mml(THEMES[take])
    pyxel.musics[THEME_MUSIC].set([THEME_SOUND])


def play_sound(ram: bytes) -> None:
    if ram[CHEER]:
        pyxel.play(0, CHEER_SOUND)

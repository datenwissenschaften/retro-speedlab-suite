import pyxel

from retrospeedlab.games.comet_courier.actors import sprite
from retrospeedlab.games.comet_courier.codes import DYING
from retrospeedlab.games.comet_courier.layout import MODE, MODE_TIMER
from retrospeedlab.games.comet_courier.palette import BLUE, COMET, EMBER, GOLD, RED, WHITE
from retrospeedlab.games.comet_courier.pip import Pip
from retrospeedlab.games.comet_courier.tuning import (
    DYING_FRAMES,
    INVULNERABLE_FRAMES,
    PLAYFIELD_TOP,
    RUN_SPEED,
    SPRITE_OFFSET_X,
    SPRITE_OFFSET_Y,
)

RUN_CYCLE = ("Pip run 1", "Pip run 2", "Pip run 3", "Pip run 2")
WALKING = 0x40
STRIDE_SHIFT = 3
HURT_POSE_FRAMES = 24
BLAZE_TRAIL = (GOLD, EMBER, RED)
COOL_TRAIL = (COMET, BLUE)
PALETTE_SIZE = 16
AFTERIMAGE_SPACING = 3
BLAZE_COLORS = ((COMET, GOLD), (BLUE, RED))
DEATH_HOP = 3
DEATH_GRAVITY_SHIFT = 3


def pose(pip: Pip, frame: int) -> str:
    if pip.invulnerable > INVULNERABLE_FRAMES - HURT_POSE_FRAMES:
        return "Pip hurt"
    if pip.dash_timer:
        return "Pip dash"
    if not pip.grounded:
        return "Pip jump" if pip.vy < 0 else "Pip fall"
    if abs(pip.vx) > WALKING:
        return RUN_CYCLE[(pip.left >> STRIDE_SHIFT) % len(RUN_CYCLE)]
    return "Pip idle 2" if frame // 30 % 2 else "Pip idle"


def trail(pip: Pip, name: str, x: int, y: int) -> None:
    if abs(pip.vx) <= RUN_SPEED and not pip.dash_timer:
        return
    colors = BLAZE_TRAIL if pip.blazing else COOL_TRAIL
    for image, color in reversed(list(enumerate(colors, start=1))):
        for source in range(PALETTE_SIZE):
            pyxel.pal(source, color)
        offset_x = (pip.vx * image * AFTERIMAGE_SPACING) >> 8
        offset_y = (pip.vy * image * AFTERIMAGE_SPACING) >> 9
        sprite(name, x - offset_x, y - offset_y, pip.facing == 1)
    pyxel.pal()


def draw_dying(ram: bytes, pip: Pip, camera: int) -> None:
    elapsed = DYING_FRAMES - ram[MODE_TIMER]
    lift = DEATH_HOP * elapsed - (elapsed * elapsed >> DEATH_GRAVITY_SHIFT)
    placement_y = PLAYFIELD_TOP + pip.top - SPRITE_OFFSET_Y - lift
    sprite("Pip hurt", pip.left - SPRITE_OFFSET_X - camera, placement_y, elapsed // 6 % 2 == 1)


def draw_pip(ram: bytes, pip: Pip, camera: int, frame: int) -> None:
    if ram[MODE] == DYING:
        draw_dying(ram, pip, camera)
        return
    if pip.invulnerable and frame % 4 < 2:
        return
    name = pose(pip, frame)
    x, y = pip.left - SPRITE_OFFSET_X - camera, PLAYFIELD_TOP + pip.top - SPRITE_OFFSET_Y
    trail(pip, name, x, y)
    if pip.blazing:
        for source, target in BLAZE_COLORS:
            pyxel.pal(source, target)
    if pip.blazing and frame % 6 == 0:
        pyxel.pal(EMBER, WHITE)
    sprite(name, x, y, pip.facing == 1)
    pyxel.pal()

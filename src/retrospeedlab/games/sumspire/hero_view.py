from retrospeedlab.games.shared.ram import Memory, triple
from retrospeedlab.games.sumspire.art import GLUB_CANVASES
from retrospeedlab.games.sumspire.codes import DOOR, DYING
from retrospeedlab.games.sumspire.draw import centered, sprite, sprite_scaled
from retrospeedlab.games.sumspire.glub import LEFT_FACING, Glub
from retrospeedlab.games.sumspire.layout import FRAME, MODE, MODE_TIMER, SHOWN_POWER
from retrospeedlab.games.sumspire.palette import GOLD
from retrospeedlab.games.sumspire.sheet import glub_name
from retrospeedlab.games.sumspire.tuning import DOOR_FRAMES, PLAYFIELD_TOP

RUN_THRESHOLD = 0x40
RUN_STRIDE = 6
BREATH = 30
BLINK = 2
NUMBER_GAP = 9


def pose(ram: Memory, glub: Glub, frame: int) -> str:
    if ram[MODE] == DYING:
        return "hurt"
    if glub.gulp:
        return "gulp"
    if glub.lunge_timer:
        return "lunge"
    if not glub.grounded:
        return "jump" if glub.vy < 0 else "fall"
    if abs(glub.vx) > RUN_THRESHOLD:
        return "run" if frame // RUN_STRIDE % 2 else "idle"
    return "squash" if frame // BREATH % 2 else "idle"


def draw_glub(ram: Memory, glub: Glub) -> None:
    frame = ram[FRAME]
    width, height = GLUB_CANVASES[glub.size]
    left, top = glub.center_x - width // 2, PLAYFIELD_TOP + glub.bottom + 1 - height
    name = glub_name(glub.size, pose(ram, glub, frame))
    if ram[MODE] == DOOR:
        sprite_scaled(name, glub.center_x, top + height // 2, ram[MODE_TIMER] / DOOR_FRAMES)
        return
    if glub.invulnerable and frame // BLINK % 2:
        return
    sprite(name, left, top, glub.facing == LEFT_FACING)
    label = str(triple(ram, SHOWN_POWER))
    centered(glub.center_x, PLAYFIELD_TOP + glub.top - NUMBER_GAP - 2, label, GOLD, 1)

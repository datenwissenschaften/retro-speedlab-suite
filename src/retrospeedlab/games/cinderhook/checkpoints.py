from retrospeedlab.games.cinderhook.anchors import mend_anchors
from retrospeedlab.games.cinderhook.boss import wake_boss
from retrospeedlab.games.cinderhook.camera import snap_camera
from retrospeedlab.games.cinderhook.codes import BOSS_ROAR, NO_ANCHOR, ROPE_IDLE
from retrospeedlab.games.cinderhook.courses import current_course
from retrospeedlab.games.cinderhook.drops import clear_drops
from retrospeedlab.games.cinderhook.effects import signal
from retrospeedlab.games.cinderhook.layout import (
    BANNER,
    CHAIN,
    CHECK_INDEX,
    CHECK_SPOOLS,
    CHECK_X,
    CHECK_Y,
    COYOTE,
    FACING,
    FURTHEST,
    GROUNDED,
    HOOK_BUFFER,
    JUMP_BUFFER,
    JUMPING,
    LIT,
    PARTICLE_NEXT,
    PARTICLES,
    ROPE,
    SPLIT,
    SPOOL_BYTES,
    SPOOLS,
    STAGE_CLOCK,
    STRAIN,
    TARGET,
    TRAIL,
    WICK,
)
from retrospeedlab.games.cinderhook.motion import set_hero_position, set_velocity
from retrospeedlab.games.cinderhook.stages import in_boss_stage
from retrospeedlab.games.cinderhook.tuning import BANNER_FRAMES, SUBPIXELS, WICK_MAX
from retrospeedlab.games.shared.ram import set_triple, set_word, word

CENTER = SUBPIXELS // 2
UNLIT = 0xFF


def place_hero(ram: bytearray, x: int, y: int) -> None:
    set_hero_position(ram, x * SUBPIXELS + CENTER, y * SUBPIXELS + CENTER)
    set_velocity(ram, 0, 0)
    ram[ROPE], ram[TARGET], ram[GROUNDED], ram[COYOTE] = ROPE_IDLE, NO_ANCHOR, 0, 0
    ram[HOOK_BUFFER], ram[JUMP_BUFFER], ram[JUMPING], ram[CHAIN], ram[FACING] = 0, 0, 0, 0, 0
    set_word(ram, WICK, WICK_MAX)


def respawn(ram: bytearray) -> None:
    place_hero(ram, word(ram, CHECK_X), word(ram, CHECK_Y))
    ram[SPOOLS : SPOOLS + SPOOL_BYTES] = ram[CHECK_SPOOLS : CHECK_SPOOLS + SPOOL_BYTES]
    mend_anchors(ram)
    clear_drops(ram)
    snap_camera(ram, current_course(ram))


def clear_effects(ram: bytearray) -> None:
    ram[TRAIL:PARTICLE_NEXT] = bytes(PARTICLE_NEXT - TRAIL)
    ram[PARTICLES:STRAIN] = bytes(STRAIN - PARTICLES)


def begin_stage(ram: bytearray) -> None:
    course = current_course(ram)
    set_word(ram, CHECK_X, course.start[0])
    set_word(ram, CHECK_Y, course.start[1])
    set_word(ram, FURTHEST, course.start[0])
    set_word(ram, LIT, 0)
    set_word(ram, STAGE_CLOCK, 0)
    set_triple(ram, SPLIT, 0)
    ram[CHECK_INDEX], ram[BANNER] = UNLIT, BANNER_FRAMES
    ram[CHECK_SPOOLS : CHECK_SPOOLS + SPOOL_BYTES] = bytes(SPOOL_BYTES)
    clear_effects(ram)
    respawn(ram)
    if in_boss_stage(ram):
        wake_boss(ram)
        signal(ram, BOSS_ROAR)

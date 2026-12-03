from retrospeedlab.games.cinderhook.boss import update_boss
from retrospeedlab.games.cinderhook.camera import follow
from retrospeedlab.games.cinderhook.codes import ASH, CLEAR, DIE, DYING, FINALE, JINGLE, MUSIC, ROPE_IDLE, SMOKE
from retrospeedlab.games.cinderhook.courses import current_course
from retrospeedlab.games.cinderhook.drops import drop_hit, update_drops
from retrospeedlab.games.cinderhook.effects import burst, shake, signal
from retrospeedlab.games.cinderhook.hazards import hazard_hit
from retrospeedlab.games.cinderhook.hero import update_hero
from retrospeedlab.games.cinderhook.layout import (
    BANNER,
    DEATHS,
    FURTHEST,
    MODE,
    MODE_TIMER,
    ROPE,
    SPLIT,
    SPLIT_SIZE,
    STAGE,
    STAGE_CLOCK,
    STAGE_DEATHS,
    STAGE_SPLITS,
)
from retrospeedlab.games.cinderhook.motion import hero_pixel
from retrospeedlab.games.cinderhook.pickups import collect_spools, light_braziers
from retrospeedlab.games.cinderhook.rope import update_rope
from retrospeedlab.games.cinderhook.stages import in_boss_stage
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.cinderhook.tuning import CLEAR_FRAMES, COUNT_LIMIT, DYING_FRAMES
from retrospeedlab.games.shared.ram import set_word, word

BYTE_LIMIT = 0xFF


def die(ram: bytearray) -> None:
    ram[MODE], ram[MODE_TIMER], ram[ROPE] = DYING, DYING_FRAMES, ROPE_IDLE
    set_word(ram, DEATHS, min(COUNT_LIMIT, word(ram, DEATHS) + 1))
    ram[STAGE_DEATHS + ram[STAGE]] = min(BYTE_LIMIT, ram[STAGE_DEATHS + ram[STAGE]] + 1)
    signal(ram, DIE)
    shake(ram, 6)
    spot = hero_pixel(ram)
    burst(ram, spot, SMOKE, 10, 8)
    burst(ram, spot, ASH, 6, 10)


def record_split(ram: bytearray) -> None:
    split = STAGE_SPLITS + ram[STAGE] * SPLIT_SIZE
    ram[split : split + SPLIT_SIZE] = ram[SPLIT : SPLIT + SPLIT_SIZE]


def clear_stage(ram: bytearray) -> None:
    record_split(ram)
    ram[MODE], ram[MODE_TIMER] = CLEAR, CLEAR_FRAMES
    signal(ram, JINGLE)


def tick_stage(ram: bytearray, course: Course) -> None:
    set_word(ram, STAGE_CLOCK, min(COUNT_LIMIT, word(ram, STAGE_CLOCK) + 1))
    ram[BANNER] = max(0, ram[BANNER] - 1)
    if in_boss_stage(ram):
        update_boss(ram)
        update_drops(ram, course)


def endangered(ram: bytearray, course: Course) -> bool:
    return hazard_hit(ram, course) or (in_boss_stage(ram) and drop_hit(ram))


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    course = current_course(ram)
    update_rope(ram, course, held, pressed)
    update_hero(ram, course, held, pressed)
    collect_spools(ram, course)
    light_braziers(ram, course)
    tick_stage(ram, course)
    if ram[MODE] == FINALE:
        record_split(ram)
        signal(ram, MUSIC)
        return
    if endangered(ram, course):
        die(ram)
        return
    x = hero_pixel(ram)[0]
    set_word(ram, FURTHEST, max(word(ram, FURTHEST), x))
    follow(ram, course)
    if not in_boss_stage(ram) and x >= course.goal_x:
        clear_stage(ram)

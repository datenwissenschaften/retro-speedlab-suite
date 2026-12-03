from retrospeedlab.games.hailward.beam import Beam, covers
from retrospeedlab.games.hailward.codes import (
    CROWN_HIT,
    FREEZE_BANNER,
    GLITTER,
    HAIL,
    HEART_BANNER,
    ICEFALL,
    SHARD,
    STEAM,
    THUNDER,
)
from retrospeedlab.games.hailward.effects import banner, burst, shake, signal
from retrospeedlab.games.hailward.hail import drop_hail
from retrospeedlab.games.hailward.layout import (
    CROWN_CLOCK,
    CROWN_DIR,
    CROWN_FLASH,
    CROWN_GROW,
    CROWN_PHASE,
    CROWN_X,
    HEART,
    ICICLE_HEALTH,
    RNG,
    WAVE_CLOCK,
)
from retrospeedlab.games.hailward.tuning import (
    CROWN_LEFT,
    CROWN_PHASES,
    CROWN_RIGHT,
    CROWN_SPEED,
    CROWN_SPEEDUP,
    CROWN_Y,
    GROW_FRAMES,
    HEART_HP,
    HEART_RADIUS,
    ICICLE_HP,
    ICICLE_LENGTHS,
    ICICLE_OFFSETS,
    ICICLES,
    LANTERN_X,
    LANTERN_Y,
    SUBPIXELS,
    VILLAGE_TOP,
)
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import Memory, set_byte, set_word, signed_byte, word

CROWN_START = 196
FIRST_ATTACK = 90
ICICLE_TOP = CROWN_Y + 10
ICICLE_RADIUS = 5
JAVELIN_TARGET = 44
JAVELIN_EVERY, ATTACK_SPEEDUP = 84, 12
JAVELIN_FALL, DROP_FALL = 10, 12
HIT_SOUND_EVERY = 8
BREAK_SHAKE = 8
HEART_PART = ICICLES
PHASE_WORTH = ICICLES * ICICLE_HP


def crown_x(ram: Memory) -> int:
    return word(ram, CROWN_X) // SUBPIXELS


def icicles_left(ram: Memory) -> list[int]:
    return [index for index in range(ICICLES) if ram[ICICLE_HEALTH + index]]


def exposed(ram: Memory) -> bool:
    return not icicles_left(ram)


def icicle_spot(ram: Memory, index: int) -> tuple[int, int]:
    return crown_x(ram) + ICICLE_OFFSETS[index], ICICLE_TOP + ICICLE_LENGTHS[index] // 2


def heart_spot(ram: Memory) -> tuple[int, int]:
    return crown_x(ram), CROWN_Y + 4


def phase(ram: Memory) -> int:
    return min(ram[CROWN_PHASE], CROWN_PHASES - 1)


def crown_damage(ram: Memory) -> int:
    icicles = sum(ICICLE_HP - min(ICICLE_HP, ram[ICICLE_HEALTH + index]) for index in range(ICICLES))
    return phase(ram) * PHASE_WORTH + icicles + HEART_HP - min(HEART_HP, word(ram, HEART))


def refreeze(ram: bytearray) -> None:
    for index in range(ICICLES):
        ram[ICICLE_HEALTH + index] = ICICLE_HP


def start_crown(ram: bytearray) -> None:
    set_word(ram, CROWN_X, CROWN_START * SUBPIXELS)
    set_byte(ram, CROWN_DIR, -1)
    set_word(ram, HEART, HEART_HP)
    ram[CROWN_CLOCK], ram[CROWN_PHASE] = FIRST_ATTACK, 0
    refreeze(ram)


def drift_crown(ram: bytearray) -> None:
    x = crown_x(ram)
    if x <= CROWN_LEFT or x >= CROWN_RIGHT:
        set_byte(ram, CROWN_DIR, 1 if x <= CROWN_LEFT else -1)
    speed = CROWN_SPEED + CROWN_SPEEDUP * phase(ram)
    set_word(ram, CROWN_X, word(ram, CROWN_X) + signed_byte(ram, CROWN_DIR) * speed)


def part_spot(ram: Memory, part: int) -> tuple[int, int]:
    return heart_spot(ram) if part == HEART_PART else icicle_spot(ram, part)


def distance_along(spot: tuple[int, int], beam: Beam) -> int:
    return (spot[0] - LANTERN_X) * beam.dx + (spot[1] - LANTERN_Y) * beam.dy


def struck_part(ram: Memory, beam: Beam) -> int:
    if ram[CROWN_GROW]:
        return -1
    parts = [HEART_PART] if exposed(ram) else icicles_left(ram)
    radii = {part: HEART_RADIUS if part == HEART_PART else ICICLE_RADIUS for part in parts}
    hit = [part for part in parts if covers(beam, *part_spot(ram, part), radii[part])]
    if not hit:
        return -1
    return min(hit, key=lambda part: distance_along(part_spot(ram, part), beam))


def snap_icicle(ram: bytearray, index: int) -> None:
    spot = icicle_spot(ram, index)
    burst(ram, GLITTER, spot, 8, 8)
    drop_hail(ram, SHARD, spot, (0, DROP_FALL))
    signal(ram, ICEFALL)
    if exposed(ram):
        banner(ram, HEART_BANNER, 0)
        shake(ram, BREAK_SHAKE)


def heat_heart(ram: bytearray, heat: int) -> None:
    threshold = HEART_HP * (CROWN_PHASES - 1 - phase(ram)) // CROWN_PHASES
    set_word(ram, HEART, max(0, word(ram, HEART) - heat))
    if word(ram, WAVE_CLOCK) % HIT_SOUND_EVERY == 0:
        x, y = heart_spot(ram)
        burst(ram, STEAM, (x, y + HEART_RADIUS), 2, 3)
    if word(ram, HEART) and word(ram, HEART) <= threshold:
        ram[CROWN_PHASE], ram[CROWN_GROW] = phase(ram) + 1, GROW_FRAMES
        refreeze(ram)
        banner(ram, FREEZE_BANNER, ram[CROWN_PHASE])
        burst(ram, GLITTER, heart_spot(ram), 12, 8)
        shake(ram, BREAK_SHAKE)
        signal(ram, THUNDER)


def heat_crown(ram: bytearray, beam: Beam) -> None:
    part = struck_part(ram, beam)
    if part < 0:
        return
    ram[CROWN_FLASH] = 3
    if word(ram, WAVE_CLOCK) % HIT_SOUND_EVERY == 0:
        signal(ram, CROWN_HIT)
    if part == HEART_PART:
        heat_heart(ram, beam.heat)
        return
    ram[ICICLE_HEALTH + part] = max(0, ram[ICICLE_HEALTH + part] - beam.heat)
    if not ram[ICICLE_HEALTH + part]:
        snap_icicle(ram, part)


def aimed_velocity(spot: tuple[int, int], fall: int) -> tuple[int, int]:
    frames = max(1, (VILLAGE_TOP - spot[1]) * SUBPIXELS // fall)
    return (JAVELIN_TARGET - spot[0]) * SUBPIXELS // frames, fall


def attack(ram: bytearray) -> None:
    if ram[CROWN_CLOCK]:
        ram[CROWN_CLOCK] -= 1
        return
    left = icicles_left(ram)
    if left:
        x, y = icicle_spot(ram, left[next_random(ram, RNG) % len(left)])
        spot = (x, y + ICICLE_LENGTHS[0] // 2)
    else:
        spot = heart_spot(ram)
    drop_hail(ram, SHARD if phase(ram) == CROWN_PHASES - 1 else HAIL, spot, aimed_velocity(spot, JAVELIN_FALL))
    pause = JAVELIN_EVERY - ATTACK_SPEEDUP * phase(ram)
    ram[CROWN_CLOCK] = pause // 2 if ram[CROWN_GROW] else pause


def update_crown(ram: bytearray, beam: Beam, flare: Beam | None) -> bool:
    ram[CROWN_FLASH] = max(0, ram[CROWN_FLASH] - 1)
    ram[CROWN_GROW] = max(0, ram[CROWN_GROW] - 1)
    drift_crown(ram)
    heat_crown(ram, beam)
    if flare is not None:
        heat_crown(ram, flare)
    attack(ram)
    return not word(ram, HEART)

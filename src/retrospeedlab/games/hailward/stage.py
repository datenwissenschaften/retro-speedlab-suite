from retrospeedlab.games.hailward.endless_waves import endless_wave
from retrospeedlab.games.hailward.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, LIGHT_MASK, WAVE
from retrospeedlab.games.hailward.waves import LAST_WAVE, WAVES, Wave
from retrospeedlab.games.shared.ram import Memory, word


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARED)


def current_wave(ram: Memory) -> Wave:
    if in_endless(ram):
        return endless_wave(word(ram, ENDLESS_SEED), cleared(ram))
    return WAVES[min(ram[WAVE], LAST_WAVE)]


def lights(ram: Memory) -> int:
    return ram[LIGHT_MASK].bit_count()

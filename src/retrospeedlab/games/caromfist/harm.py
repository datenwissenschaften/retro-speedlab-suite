from retrospeedlab.games.caromfist.body import hero_spot
from retrospeedlab.games.caromfist.codes import DOWN, FELL, HIT, PLAY, STAGGER, STAR
from retrospeedlab.games.caromfist.effects import burst, shake, signal
from retrospeedlab.games.caromfist.layout import (
    BUFFERED,
    COMBO,
    HEALTH,
    HERO_STATE,
    HERO_TIMER,
    HERO_VZ,
    HERO_Z,
    INVULNERABLE,
    KNOCK,
    LIVES,
    LIVES_LOST,
    MODE,
)
from retrospeedlab.games.caromfist.transitions import switch
from retrospeedlab.games.caromfist.tuning import (
    BYTE_LIMIT,
    DOWN_FRAMES,
    HURT_GRACE,
    KNOCK_SPEED,
    SHAKE_FRAMES,
    STAGGER_FRAMES,
)
from retrospeedlab.games.shared.ram import set_byte

HIT_LIFT = 14


def lose_life(ram: bytearray) -> None:
    ram[LIVES] = max(0, ram[LIVES] - 1)
    ram[LIVES_LOST] = min(BYTE_LIMIT, ram[LIVES_LOST] + 1)
    signal(ram, FELL)
    shake(ram, SHAKE_FRAMES * 2)
    switch(ram, DOWN, DOWN_FRAMES)


def hurt_hero(ram: bytearray, damage: int, direction: int, knock: int) -> None:
    if ram[INVULNERABLE] or ram[MODE] != PLAY:
        return
    x, y = hero_spot(ram)
    burst(ram, (x, y - HIT_LIFT), STAR, 6, 2)
    ram[HEALTH] = max(0, ram[HEALTH] - damage)
    signal(ram, HIT)
    shake(ram, SHAKE_FRAMES)
    ram[HERO_STATE], ram[HERO_TIMER], ram[HERO_Z], ram[HERO_VZ] = STAGGER, STAGGER_FRAMES, 0, 0
    ram[COMBO], ram[BUFFERED], ram[INVULNERABLE] = 0, 0, HURT_GRACE
    set_byte(ram, KNOCK, direction * KNOCK_SPEED * knock)
    if not ram[HEALTH]:
        lose_life(ram)

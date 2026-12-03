from retrospeedlab.games.shared.ram import set_word, signed_word, word
from retrospeedlab.games.zenith_rush.bosses import BOSSES, LANCE, RADIAL, SPRAY, SUMMON, VOLLEY, Attack, Boss, Phase
from retrospeedlab.games.zenith_rush.bullets import aimed_fan, clear_bullets, fan, open_lane, ring
from retrospeedlab.games.zenith_rush.codes import (
    ALARM,
    BIG_BOOM,
    BOOM,
    BOSS_DOWN,
    BOSS_HIT,
    CLEAR,
    DEFEATED,
    ENTERING,
    FALLEN,
    FENCE,
    FIGHTING,
    MUSIC,
    NO_BOSS,
    ORB,
    PELLET,
)
from retrospeedlab.games.zenith_rush.course import current_stage
from retrospeedlab.games.zenith_rush.effects import add_score, flash, shake, signal, spark
from retrospeedlab.games.zenith_rush.foes import FOE_BASES, foe_x, foe_y, remove_foe, spawn_foe
from retrospeedlab.games.zenith_rush.layout import (
    BANNER,
    BOSS_ATTACK,
    BOSS_CLOCK,
    BOSS_FLASH,
    BOSS_HP,
    BOSS_PHASE,
    BOSS_SPIN,
    BOSS_STATE,
    BOSS_TIMER,
    BOSS_X,
    BOSS_Y,
    FOE_KIND,
    LEVEL,
    SHIP_X,
)
from retrospeedlab.games.zenith_rush.modes import switch
from retrospeedlab.games.zenith_rush.stages import FINAL_LEVEL
from retrospeedlab.games.zenith_rush.trig import DOWN, sine
from retrospeedlab.games.zenith_rush.tuning import (
    BANNER_FRAMES,
    BOSS_BONUS,
    CLEAR_FRAMES,
    DEFEATED_FRAMES,
    FLASH_FRAMES,
    SHAKE_BOSS,
    SUB,
)

CENTRE_X = 128
ENTRY_Y = -40
ENTRY_SPEED = 12
SWAY_SCALE = 16
HIT_FLASH = 4
PHASE_SHAKE = 16
MUZZLE_DROP = 10
SUMMON_DROP = 16


def boss_of(ram: bytes | bytearray) -> Boss:
    return BOSSES[current_stage(ram).boss]


def boss_x(ram: bytes | bytearray) -> int:
    return signed_word(ram, BOSS_X) // SUB


def boss_y(ram: bytes | bytearray) -> int:
    return signed_word(ram, BOSS_Y) // SUB


def phase_of(ram: bytes | bytearray) -> Phase:
    return boss_of(ram).phases[ram[BOSS_PHASE]]


def attack_of(ram: bytes | bytearray) -> Attack:
    attacks = phase_of(ram).attacks
    return attacks[ram[BOSS_ATTACK] % len(attacks)]


def winding_up(ram: bytes | bytearray) -> bool:
    return ram[BOSS_STATE] == FIGHTING and word(ram, BOSS_TIMER) < attack_of(ram).windup


def boss_box(ram: bytes | bytearray) -> tuple[int, int, int, int] | None:
    if ram[BOSS_STATE] != FIGHTING:
        return None
    boss = boss_of(ram)
    return boss_x(ram), boss_y(ram), boss.half_width, boss.half_height


def begin_boss(ram: bytearray) -> None:
    ram[BOSS_STATE], ram[BOSS_PHASE], ram[BOSS_ATTACK], ram[BOSS_SPIN], ram[BOSS_FLASH] = ENTERING, 0, 0, 0, 0
    set_word(ram, BOSS_X, CENTRE_X * SUB)
    set_word(ram, BOSS_Y, ENTRY_Y * SUB & 0xFFFF)
    set_word(ram, BOSS_HP, boss_of(ram).hp)
    set_word(ram, BOSS_TIMER, 0)
    set_word(ram, BOSS_CLOCK, 0)
    ram[BANNER] = BANNER_FRAMES
    signal(ram, ALARM | MUSIC)


def summon(ram: bytearray, attack: Attack, x: int, y: int) -> None:
    if attack.kind == FENCE:
        spawn_foe(ram, FENCE, attack.spread, y + SUMMON_DROP, 0)
        return
    for side in (-1, 1):
        spawn_foe(ram, attack.kind, x + side * attack.spread, y + SUMMON_DROP, attack.speed)


def lances(ram: bytearray, attack: Attack) -> None:
    first = ram[SHIP_X] - attack.spread * (attack.count - 1) // 2
    for index in range(attack.count):
        open_lane(ram, first + index * attack.spread)


def strike(ram: bytearray, attack: Attack) -> None:
    x, y = boss_x(ram), boss_y(ram)
    muzzle = (x * SUB, (y + MUZZLE_DROP) * SUB)
    if attack.pattern == SPRAY:
        aimed_fan(ram, PELLET, *muzzle, attack.count, attack.spread, attack.speed)
    elif attack.pattern == RADIAL:
        ring(ram, ORB, *muzzle, attack.count, ram[BOSS_SPIN], attack.speed)
        ram[BOSS_SPIN] = (ram[BOSS_SPIN] + attack.spread) & 0xFF
    elif attack.pattern == VOLLEY:
        fan(ram, PELLET, *muzzle, DOWN, attack.count, attack.spread, attack.speed)
    elif attack.pattern == SUMMON:
        summon(ram, attack, x, y)
    elif attack.pattern == LANCE:
        lances(ram, attack)


def run_attack(ram: bytearray) -> None:
    attack, clock = attack_of(ram), word(ram, BOSS_TIMER)
    since = clock - attack.windup
    if since >= 0 and since % attack.gap == 0 and since // attack.gap < attack.volleys:
        strike(ram, attack)
    if clock + 1 >= attack.frames:
        ram[BOSS_ATTACK] = (ram[BOSS_ATTACK] + 1) % len(phase_of(ram).attacks)
        set_word(ram, BOSS_TIMER, 0)
        return
    set_word(ram, BOSS_TIMER, clock + 1)


def sway(ram: bytearray) -> None:
    clock = word(ram, BOSS_CLOCK) + 1
    set_word(ram, BOSS_CLOCK, clock & 0xFFFF)
    phase = phase_of(ram)
    set_word(ram, BOSS_X, (CENTRE_X * SUB + sine(clock * phase.pace // SWAY_SCALE) * phase.sway * SUB // 64) & 0xFFFF)


def enter(ram: bytearray) -> None:
    y = signed_word(ram, BOSS_Y) + ENTRY_SPEED
    set_word(ram, BOSS_Y, y & 0xFFFF)
    if y >= boss_of(ram).home_y * SUB:
        ram[BOSS_STATE] = FIGHTING


def update_boss(ram: bytearray) -> None:
    ram[BOSS_FLASH] = max(0, ram[BOSS_FLASH] - 1)
    ram[BANNER] = max(0, ram[BANNER] - 1)
    if ram[BOSS_STATE] == ENTERING:
        enter(ram)
    elif ram[BOSS_STATE] == FIGHTING:
        sway(ram)
        run_attack(ram)


def next_phase(ram: bytearray) -> None:
    phases = boss_of(ram).phases
    while ram[BOSS_PHASE] < len(phases) - 1 and word(ram, BOSS_HP) <= phases[ram[BOSS_PHASE]].until:
        ram[BOSS_PHASE] += 1
        ram[BOSS_ATTACK] = 0
        set_word(ram, BOSS_TIMER, 0)
        shake(ram, PHASE_SHAKE)
        clear_bullets(ram)
        spark(ram, boss_x(ram), boss_y(ram), BIG_BOOM)


def scatter_foes(ram: bytearray) -> None:
    for base in FOE_BASES:
        if ram[base + FOE_KIND]:
            spark(ram, foe_x(ram, base), foe_y(ram, base), BOOM)
            remove_foe(ram, base)


def fall(ram: bytearray) -> None:
    ram[BOSS_STATE] = FALLEN
    clear_bullets(ram)
    scatter_foes(ram)
    add_score(ram, BOSS_BONUS * (ram[LEVEL] + 1))
    shake(ram, SHAKE_BOSS)
    flash(ram, FLASH_FRAMES * 3)
    signal(ram, BOSS_DOWN)
    if ram[LEVEL] == FINAL_LEVEL:
        switch(ram, DEFEATED, DEFEATED_FRAMES)
    else:
        switch(ram, CLEAR, CLEAR_FRAMES)


def hurt_boss(ram: bytearray, damage: int) -> None:
    if ram[BOSS_STATE] != FIGHTING:
        return
    hp = max(0, word(ram, BOSS_HP) - damage)
    set_word(ram, BOSS_HP, hp)
    ram[BOSS_FLASH] = HIT_FLASH
    signal(ram, BOSS_HIT)
    if hp == 0:
        fall(ram)
        return
    next_phase(ram)


def reset_boss(ram: bytearray) -> None:
    ram[BOSS_STATE] = NO_BOSS

from retrospeedlab.games.caromfist.body import FOE_BASES, camera, foe_spot
from retrospeedlab.games.caromfist.codes import (
    CLEAR,
    CLEAR_BANNER,
    CONFETTI,
    DUST,
    FANFARE,
    FINALE,
    GO,
    INTRO,
    MUSIC,
    NONE,
    STAND,
    STAR,
)
from retrospeedlab.games.caromfist.effects import banner, burst, shake, signal
from retrospeedlab.games.caromfist.layout import (
    BOSS_HP,
    CAMERA,
    CARGO,
    CARGO_SIZE,
    CARGO_SLOTS,
    CLEARED,
    COMBO,
    COMBO_TIMER,
    DISTRICT,
    DISTRICT_SPLITS,
    ENGAGED,
    FACING,
    FOE_KIND,
    FOE_SIZE,
    FOE_SLOTS,
    FOES,
    GO_TIMER,
    HEALTH,
    HERO_STATE,
    HERO_TIMER,
    HERO_VZ,
    HERO_X,
    HERO_Y,
    HERO_Z,
    INVULNERABLE,
    LOCK,
    MODE,
    MODE_TIMER,
    SNACK,
    SNACK_X,
    SPLIT_SIZE,
    SPLIT_START,
    STREET,
    TIMER,
)
from retrospeedlab.games.caromfist.stage import district_index, in_endless, last_district
from retrospeedlab.games.caromfist.tuning import (
    BYTE_LIMIT,
    CLEAR_FRAMES,
    COUNT_LIMIT,
    FINALE_FRAMES,
    FULL_HEALTH,
    GO_FRAMES,
    HERO_START_X,
    HERO_START_Y,
    INTRO_FRAMES,
    LOCK_HEAL,
)
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

KO_SHAKE = 24


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def clear_cargo(ram: bytearray) -> None:
    ram[CARGO : CARGO + CARGO_SLOTS * CARGO_SIZE] = bytes(CARGO_SLOTS * CARGO_SIZE)


def clear_foes(ram: bytearray) -> None:
    ram[FOES : FOES + FOE_SLOTS * FOE_SIZE] = bytes(FOE_SLOTS * FOE_SIZE)


def begin_district(ram: bytearray) -> None:
    ram[LOCK], ram[ENGAGED], ram[SNACK], ram[BOSS_HP] = 0, 0, 0, 0
    set_word(ram, CAMERA, 0)
    set_word(ram, STREET, 0)
    set_word(ram, HERO_X, HERO_START_X)
    ram[HERO_Y], ram[HERO_Z], ram[HERO_VZ], ram[FACING] = HERO_START_Y, 0, 0, 0
    ram[HERO_STATE], ram[HERO_TIMER], ram[COMBO], ram[COMBO_TIMER] = STAND, 0, 0, 0
    ram[HEALTH], ram[INVULNERABLE] = FULL_HEALTH, 0
    clear_foes(ram)
    clear_cargo(ram)
    cue(ram, INTRO, INTRO_FRAMES)


def rebase(ram: bytearray) -> None:
    shift = camera(ram)
    set_word(ram, HERO_X, word(ram, HERO_X) - shift)
    set_word(ram, CAMERA, 0)
    if ram[SNACK] and word(ram, SNACK_X) >= shift:
        set_word(ram, SNACK_X, word(ram, SNACK_X) - shift)
    else:
        ram[SNACK] = 0


def lock_cleared(ram: bytearray) -> None:
    ram[ENGAGED] = 0
    clear_cargo(ram)
    ram[HEALTH] = min(FULL_HEALTH, ram[HEALTH] + LOCK_HEAL)
    if in_endless(ram):
        set_word(ram, CLEARED, min(COUNT_LIMIT, word(ram, CLEARED) + 1))
    else:
        ram[LOCK] = min(BYTE_LIMIT, ram[LOCK] + 1)
    ram[GO_TIMER] = GO_FRAMES
    banner(ram, CLEAR_BANNER, 0)
    signal(ram, GO)
    rebase(ram)


def record_split(ram: bytearray) -> None:
    split = triple(ram, TIMER) - triple(ram, SPLIT_START)
    set_triple(ram, DISTRICT_SPLITS + district_index(ram) * SPLIT_SIZE, split)


def knock_out_crew(ram: bytearray) -> None:
    for base in FOE_BASES:
        if ram[base + FOE_KIND] != NONE:
            burst(ram, foe_spot(ram, base), DUST, 6, 2)
    clear_foes(ram)


def district_cleared(ram: bytearray, spot: tuple[int, int]) -> None:
    record_split(ram)
    knock_out_crew(ram)
    ram[ENGAGED] = 0
    clear_cargo(ram)
    burst(ram, spot, STAR, 16, 4)
    burst(ram, spot, CONFETTI, 12, 3)
    shake(ram, KO_SHAKE)
    signal(ram, FANFARE)
    switch(ram, FINALE if last_district(ram) else CLEAR, FINALE_FRAMES if last_district(ram) else CLEAR_FRAMES)


def next_district(ram: bytearray) -> None:
    ram[DISTRICT] = min(BYTE_LIMIT, ram[DISTRICT] + 1)
    set_triple(ram, SPLIT_START, triple(ram, TIMER))
    begin_district(ram)

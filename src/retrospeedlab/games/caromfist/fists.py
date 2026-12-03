from retrospeedlab.games.caromfist.body import FOE_BASES, facing, foe_spot, hero_spot, place_foe
from retrospeedlab.games.caromfist.boss import boss_spot, hurt_boss
from retrospeedlab.games.caromfist.cargo import CARGO_BASES, cargo_spot, struck_cargo
from retrospeedlab.games.caromfist.carom import launch
from retrospeedlab.games.caromfist.codes import (
    AIR,
    CRATE,
    HITTABLE,
    HURT,
    JAB,
    KICK,
    LAUNCH,
    NONE,
    PUNCH,
    SPARK,
    STAND,
    UPPER,
    WHIFF,
)
from retrospeedlab.games.caromfist.effects import burst, signal
from retrospeedlab.games.caromfist.layout import (
    AIM,
    BOSS_HP,
    BUFFERED,
    CARGO_KIND,
    COMBO,
    COMBO_TIMER,
    FACING,
    FOE_FLASH,
    FOE_HITS,
    FOE_HP,
    FOE_KIND,
    FOE_STATE,
    FOE_TIMER,
    HERO_STATE,
    HERO_TIMER,
    KICKED,
)
from retrospeedlab.games.caromfist.tuning import (
    BOSS_HALF,
    CARGO_HALF,
    COMBO_WINDOW,
    DEPTH_REACH,
    HITS_TO_LAUNCH,
    JAB_ACTIVE,
    JAB_FRAMES,
    KICK_REACH,
    LAUNCH_ACTIVE,
    LAUNCH_FRAMES,
    LAUNCHER_STEP,
    REACH,
    REACH_NEAR,
    STUN_FRAMES,
)
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP
from retrospeedlab.games.shared.ram import set_byte, signed_byte

FLASH_FRAMES = 6
NUDGE = 2
CONTACT_HEIGHT = 14
BOSS_DEPTH_SLACK = 3
CRATE_DEPTH_SLACK = 2


def in_reach(ram: bytearray, spot: tuple[int, int], reach: int, depth: int) -> bool:
    hx, hy = hero_spot(ram)
    ahead = (spot[0] - hx) * facing(ram)
    return REACH_NEAR <= ahead <= reach and abs(spot[1] - hy) <= depth


def aim(ram: bytearray, held: int) -> None:
    set_byte(ram, AIM, (held & DOWN > 0) - (held & UP > 0))
    turn = (held & RIGHT > 0) - (held & LEFT > 0)
    if turn:
        ram[FACING] = int(turn < 0)


def punch_foe(ram: bytearray, base: int, launcher: bool) -> None:
    ram[base + FOE_HP] = max(0, ram[base + FOE_HP] - 1)
    ram[base + FOE_HITS] += 1
    ram[base + FOE_FLASH] = FLASH_FRAMES
    x, y = foe_spot(ram, base)
    burst(ram, (x, y - CONTACT_HEIGHT), SPARK, 3, 2)
    if launcher or ram[base + FOE_HITS] >= HITS_TO_LAUNCH or not ram[base + FOE_HP]:
        launch(ram, base, facing(ram), signed_byte(ram, AIM), 0)
        return
    ram[base + FOE_STATE], ram[base + FOE_TIMER] = HURT, STUN_FRAMES
    place_foe(ram, base, x + facing(ram) * NUDGE)


def hit_foes(ram: bytearray, reach: int, launcher: bool, first_only: bool) -> bool:
    landed = False
    for base in FOE_BASES:
        if ram[base + FOE_KIND] == NONE or ram[base + FOE_STATE] not in HITTABLE:
            continue
        if in_reach(ram, foe_spot(ram, base), reach, DEPTH_REACH):
            punch_foe(ram, base, launcher)
            landed = True
            if first_only:
                return True
    return landed


def hit_scenery(ram: bytearray, reach: int) -> bool:
    landed = False
    if ram[BOSS_HP] and in_reach(ram, boss_spot(ram), reach + BOSS_HALF, DEPTH_REACH + BOSS_DEPTH_SLACK):
        hurt_boss(ram, 1, True, facing(ram))
        landed = True
    for crate in CARGO_BASES:
        if ram[crate + CARGO_KIND] == CRATE and in_reach(
            ram, cargo_spot(ram, crate), reach + CARGO_HALF, DEPTH_REACH + CRATE_DEPTH_SLACK
        ):
            struck_cargo(ram, crate)
            landed = True
    return landed


def strike(ram: bytearray, launcher: bool) -> None:
    landed = hit_foes(ram, REACH, launcher, False)
    landed = hit_scenery(ram, REACH) or landed
    signal(ram, (UPPER if launcher else JAB) if landed else WHIFF)


def start_punch(ram: bytearray, held: int) -> None:
    aim(ram, held)
    step = ram[COMBO] + 1
    launcher = step >= LAUNCHER_STEP
    ram[HERO_STATE] = LAUNCH if launcher else PUNCH
    ram[HERO_TIMER] = LAUNCH_FRAMES if launcher else JAB_FRAMES
    ram[COMBO], ram[COMBO_TIMER], ram[BUFFERED] = 0 if launcher else step, 0, 0


def press_attack(ram: bytearray, held: int) -> None:
    state = ram[HERO_STATE]
    if state == AIR and not ram[KICKED]:
        aim(ram, held)
        ram[HERO_STATE], ram[KICKED] = KICK, 1
        signal(ram, WHIFF)
    elif state == STAND:
        start_punch(ram, held)
    elif state in (PUNCH, LAUNCH):
        ram[BUFFERED] = 1


def kick(ram: bytearray) -> None:
    if hit_foes(ram, KICK_REACH, True, True) or hit_scenery(ram, KICK_REACH):
        ram[HERO_STATE] = AIR
        signal(ram, UPPER)


def swing(ram: bytearray, held: int) -> None:
    launcher = ram[HERO_STATE] == LAUNCH
    duration, active = (LAUNCH_FRAMES, LAUNCH_ACTIVE) if launcher else (JAB_FRAMES, JAB_ACTIVE)
    ram[HERO_TIMER] = max(0, ram[HERO_TIMER] - 1)
    if duration - ram[HERO_TIMER] == active:
        strike(ram, launcher)
    if ram[HERO_TIMER]:
        return
    ram[HERO_STATE], ram[COMBO_TIMER] = STAND, 0 if launcher else COMBO_WINDOW
    if ram[BUFFERED]:
        start_punch(ram, held)


def update_fists(ram: bytearray, held: int) -> None:
    state = ram[HERO_STATE]
    if state in (PUNCH, LAUNCH):
        swing(ram, held)
    elif state == KICK:
        kick(ram)
    elif ram[COMBO_TIMER]:
        ram[COMBO_TIMER] -= 1
        if not ram[COMBO_TIMER]:
            ram[COMBO] = 0

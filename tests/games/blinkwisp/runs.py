from collections.abc import Callable

from retrospeedlab.engine.route import Route
from retrospeedlab.games.blinkwisp import cartridge
from retrospeedlab.games.blinkwisp.boss import boss_center
from retrospeedlab.games.blinkwisp.codes import INTRO, PLAY, WIN
from retrospeedlab.games.blinkwisp.gloam import FEED
from retrospeedlab.games.blinkwisp.layout import (
    AREA,
    BOSS_HP,
    BOSS_MODE,
    FLIPPED,
    LIT,
    MODE,
    WISP_COOLDOWN,
    WISP_FLYING,
)
from retrospeedlab.games.blinkwisp.moths import living
from retrospeedlab.games.blinkwisp.story import OUTRO
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.speedrun.routes import RUNS, compressed
from tests.games.blinkwisp.pilot import Pilot, wisp_x, wisp_y

FULL_RUN = RUNS / "blinkwisp" / "full.route"
MOTH_THROWS = 12
BOSS_FRAMES = 4000
BOSS_POST = (24, 88)
BOSS_LANE = (40, 88)
WIN_WAIT = 400 + OUTRO.frames
VICTORY_FRAMES = 120


def started() -> Pilot:
    pilot = Pilot(cartridge.reset, cartridge.step, False)
    pilot.press("", 30)
    pilot.tap("START")
    pilot.tap("A")
    pilot.playing()
    return pilot


def started_at(area: int) -> Pilot:
    pilot = Pilot(cartridge.reset, cartridge.step, False)
    pilot.tap("START")
    pilot.tap("A")
    if pilot.ram[MODE] != INTRO:
        raise RuntimeError("START did not open the first area")
    pilot.ram[AREA] = area
    pilot.playing()
    return pilot


def burn_moths(pilot: Pilot, direction: str) -> None:
    for _ in range(MOTH_THROWS):
        if not living(pilot.ram):
            return
        pilot.throw(direction)
        pilot.settled()
    if living(pilot.ram):
        raise RuntimeError(f"{len(living(pilot.ram))} moths survived")


def hall_entrance(pilot: Pilot) -> None:
    pilot.walk_to(120, 104)
    pilot.throw("UP")
    pilot.next_room("RIGHT")
    pilot.walk_to(88, 104)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 170, 100)
    pilot.walk_to(200, 72)
    pilot.throw("UP")
    pilot.walk_to(200, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(24, 104)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 88, 100)


def stepping_shortcut(pilot: Pilot) -> None:
    hall_entrance(pilot)
    pilot.walk_to(96, 88)
    pilot.throw("UP+RIGHT")
    pilot.blink_when(lambda ram: 118 <= wisp_x(ram) <= 136 and 36 <= wisp_y(ram) <= 58, 60)
    pilot.throw("UP")
    pilot.blink_when(lambda ram: 0 <= wisp_y(ram) <= 12, 60)
    pilot.next_room("UP")


def lamplit_hall(pilot: Pilot) -> None:
    hall_entrance(pilot)
    pilot.walk_to(88, 120)
    pilot.throw("DOWN")
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 152, 100)
    pilot.walk_to(168, 88)
    pilot.throw("UP")
    pilot.walk_to(168, 104)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 214, 100)
    pilot.next_room("RIGHT")
    pilot.walk_to(24, 120)
    pilot.throw("DOWN")
    pilot.walk_to(40, 104)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 84, 100)
    pilot.walk_to(88, 72)
    pilot.throw("UP")
    pilot.walk_to(88, 104)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 200, 100)
    pilot.walk_to(216, 60)
    pilot.throw("UP")
    pilot.walk_to(216, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(24, 104)
    pilot.throw("UP")
    pilot.walk_to(24, 40)
    pilot.walk_to(88, 40)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 170, 100)
    pilot.walk_to(232, 40)
    pilot.walk_to(232, 56)
    pilot.throw("UP")
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(40, 104)
    pilot.throw("RIGHT")
    pilot.walk_to(24, 104)
    pilot.throw("UP")
    pilot.walk_to(40, 88)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 200, 120)
    pilot.walk_to(200, 104)
    pilot.throw("LEFT")
    pilot.walk_to(232, 104)
    pilot.throw("UP")
    pilot.walk_off("RIGHT")


def gallery_entrance(pilot: Pilot) -> None:
    pilot.walk_to(184, 88)
    pilot.throw("UP")
    pilot.walk_to(72, 140)
    pilot.throw("DOWN")
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(24, 136)
    pilot.throw("DOWN")
    pilot.walk_to(40, 72)
    pilot.throw("UP")
    pilot.blink_when(lambda ram: word(ram, LIT) == 3 and wisp_x(ram) >= 190 and 64 <= wisp_y(ram) <= 140, 140)


def bank_shortcut(pilot: Pilot) -> None:
    gallery_entrance(pilot)
    pilot.walk_to(216, 104)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 238, 60)
    pilot.next_room("RIGHT")


def mirror_gallery(pilot: Pilot) -> None:
    gallery_entrance(pilot)
    pilot.walk_to(220, 48)
    pilot.next_room("UP")
    pilot.walk_to(40, 168)
    pilot.throw("LEFT")
    pilot.walk_to(88, 152)
    pilot.throw("UP")
    pilot.blink_when(lambda ram: 0 <= wisp_y(ram) <= 100, 100)
    pilot.walk_to(200, 88)
    pilot.throw("RIGHT")
    pilot.walk_to(56, 104)
    pilot.throw("LEFT")
    pilot.blink_when(lambda ram: 0 <= wisp_y(ram) <= 40, 120)
    pilot.walk_to(40, 24)
    pilot.next_room("RIGHT")
    pilot.walk_to(40, 168)
    pilot.throw("LEFT")
    pilot.walk_to(40, 104)
    pilot.throw("RIGHT")
    pilot.walk_to(40, 152)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 200, 120)
    pilot.walk_to(216, 56)
    pilot.walk_to(168, 56)
    pilot.throw("UP")
    pilot.walk_to(216, 56)
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(24, 104)
    pilot.walk_to(24, 140)
    pilot.throw("DOWN")
    pilot.walk_to(24, 56)
    pilot.walk_to(56, 56)
    pilot.throw("UP")
    pilot.walk_to(216, 56)
    pilot.throw("UP")
    pilot.walk_to(232, 56)
    pilot.walk_to(232, 140)
    pilot.throw("DOWN")
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    looking_glass(pilot)


def moth_garden(pilot: Pilot) -> None:
    pilot.walk_to(40, 104)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(24, 136)
    pilot.throw("DOWN")
    pilot.walk_to(56, 104)
    burn_moths(pilot, "RIGHT")
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 176, 100)
    pilot.walk_to(216, 72)
    pilot.throw("UP")
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(24, 104)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(24, 40)
    pilot.throw("UP")
    pilot.walk_to(24, 168)
    pilot.walk_to(200, 168)
    pilot.throw("RIGHT")
    pilot.walk_to(120, 152)
    pilot.throw("UP")
    pilot.blink_when(lambda ram: 0 <= wisp_y(ram) <= 40, 120)
    pilot.next_room("UP")
    pilot.walk_to(72, 168)
    burn_moths(pilot, "LEFT")
    pilot.walk_to(24, 56)
    pilot.throw("UP")
    pilot.walk_to(232, 56)
    pilot.throw("UP")
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(40, 104)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(40, 72)
    pilot.throw("UP")
    pilot.walk_to(40, 104)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 150, 120)
    pilot.walk_to(216, 136)
    pilot.throw("DOWN")
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    moonlit_pond(pilot)
    pilot.next_room("RIGHT")
    willow_bower(pilot)


def timber_forge(pilot: Pilot) -> None:
    pilot.walk_to(120, 72)
    pilot.throw("LEFT")
    pilot.settled()
    pilot.walk_to(200, 72)
    pilot.walk_to(232, 72)
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(40, 104)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(136, 24)
    pilot.throw("LEFT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 200 and wisp_y(ram) >= 80, 160)
    pilot.walk_to(216, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(40, 88)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(72, 88)
    pilot.walk_to(72, 104)
    pilot.throw("LEFT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 212, 120)
    pilot.walk_to(232, 56)
    pilot.throw("UP")
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(40, 104)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(104, 56)
    pilot.throw("UP")
    pilot.settled()
    pilot.walk_to(152, 56)
    pilot.walk_to(152, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(24, 88)
    pilot.walk_to(56, 72)
    pilot.throw("UP")
    pilot.settled()
    pilot.walk_to(88, 72)
    pilot.walk_to(88, 136)
    pilot.walk_to(56, 136)
    pilot.throw("DOWN")
    pilot.walk_to(88, 136)
    pilot.walk_to(88, 104)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(40, 104)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(56, 152)
    pilot.throw("RIGHT")
    pilot.walk_to(56, 88)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 120, 100)
    pilot.walk_to(120, 120)
    pilot.throw("DOWN")
    pilot.blink_when(lambda ram: 0 <= wisp_y(ram) <= 20, 160)
    pilot.next_room("UP")
    flue(pilot)


def clockwork_spire(pilot: Pilot) -> None:
    pilot.walk_to(120, 72)
    pilot.throw("DOWN")
    pilot.walk_to(184, 72)
    pilot.throw("UP")
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(120, 104)
    pilot.throw("UP")
    pilot.settled()
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(24, 104)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(120, 104)
    pilot.throw("UP")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 184 and 0 <= wisp_y(ram) <= 48, 200)
    pilot.walk_to(232, 40)
    pilot.walk_to(232, 104)
    pilot.next_room("RIGHT")
    pilot.walk_to(120, 120)
    pilot.throw("DOWN")
    pilot.settled()
    pilot.walk_to(208, 104)
    pilot.throw("UP")
    pilot.blink_when(lambda ram: 0 <= wisp_y(ram) <= 24, 120)
    pilot.next_room("UP")
    pilot.walk_to(208, 168)
    pilot.walk_to(24, 168)
    pilot.walk_to(24, 104)
    pilot.walk_to(40, 104)
    burn_moths(pilot, "UP")
    pilot.walk_to(24, 40)
    pilot.throw("UP")
    pilot.walk_to(40, 104)
    pilot.throw("DOWN")
    pilot.walk_to(24, 168)
    pilot.walk_to(232, 168)
    pilot.walk_to(232, 40)
    pilot.throw("UP")
    burn_moths(pilot, "LEFT")
    pilot.walk_to(200, 88)
    pilot.throw("LEFT")
    pilot.blink_when(lambda ram: 0 <= wisp_y(ram) <= 40, 160)
    pilot.next_room("UP")
    escapement(pilot)
    pilot.next_room("RIGHT")
    mainspring(pilot)


def looking_glass(pilot: Pilot) -> None:
    pilot.walk_to(56, 104)
    pilot.walk_to(56, 72)
    pilot.throw("LEFT")
    pilot.throw("RIGHT")
    pilot.walk_to(56, 136)
    pilot.throw("LEFT")
    pilot.throw("RIGHT")
    pilot.walk_to(88, 104)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 170, 100)
    pilot.walk_to(232, 104)
    pilot.walk_off("RIGHT")


def moonlit_pond(pilot: Pilot) -> None:
    pilot.walk_to(40, 104)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(24, 56)
    pilot.throw("UP")
    pilot.walk_to(24, 152)
    pilot.throw("DOWN")
    pilot.walk_to(72, 88)
    pilot.throw("RIGHT")
    pilot.walk_to(88, 104)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 168, 100)
    pilot.walk_to(232, 136)
    pilot.throw("DOWN")
    pilot.walk_to(232, 104)
    pilot.walk_off("RIGHT")


def willow_bower(pilot: Pilot) -> None:
    pilot.walk_to(24, 104)
    burn_moths(pilot, "RIGHT")
    pilot.walk_to(24, 40)
    pilot.throw("UP")
    pilot.walk_to(24, 168)
    pilot.throw("DOWN")
    pilot.walk_to(40, 104)
    pilot.throw("RIGHT")
    pilot.walk_to(40, 88)
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 208, 100)
    pilot.walk_to(216, 104)
    pilot.throw("LEFT")
    pilot.walk_to(232, 40)
    pilot.throw("UP")
    pilot.walk_to(232, 168)
    pilot.throw("DOWN")
    pilot.walk_to(232, 104)
    pilot.walk_off("RIGHT")


def flue(pilot: Pilot) -> None:
    pilot.walk_to(120, 184)
    burn_moths(pilot, "UP")
    pilot.walk_to(56, 168)
    pilot.throw("LEFT")
    pilot.walk_to(120, 152)
    pilot.throw("UP")
    pilot.blink_when(lambda ram: 0 <= wisp_y(ram) <= 72, 100)
    burn_moths(pilot, "LEFT")
    pilot.walk_to(72, 72)
    pilot.throw("LEFT")
    pilot.settled()
    pilot.walk_to(232, 72)
    pilot.throw("UP")
    pilot.walk_off("RIGHT")


def escapement(pilot: Pilot) -> None:
    pilot.walk_to(136, 184)
    pilot.throw("UP")
    pilot.blink_when(lambda ram: 0 <= wisp_y(ram) <= 100, 100)
    pilot.walk_to(120, 72)
    pilot.throw("UP")
    pilot.walk_to(104, 88)
    pilot.throw("LEFT")
    pilot.wait_until(lambda ram: ram[FLIPPED] == 1, 100)
    pilot.tap("B")
    pilot.walk_to(120, 72)
    pilot.throw("UP")
    pilot.walk_to(168, 104)
    burn_moths(pilot, "RIGHT")
    pilot.throw("RIGHT")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 196, 100)
    pilot.walk_to(232, 104)
    pilot.walk_off("RIGHT")


def mainspring(pilot: Pilot) -> None:
    pilot.walk_to(40, 104)
    pilot.throw("UP")
    pilot.blink_when(lambda ram: wisp_x(ram) >= 184, 160)
    burn_moths(pilot, "UP")
    pilot.walk_to(232, 56)
    pilot.throw("UP")
    pilot.walk_to(232, 104)
    pilot.throw("LEFT")
    pilot.walk_to(232, 136)
    pilot.throw("DOWN")
    pilot.walk_to(232, 104)
    pilot.walk_off("RIGHT")


def strike_boss(pilot: Pilot) -> None:
    pilot.walk_to(*BOSS_LANE)
    pilot.throw("UP" if boss_center(pilot.ram)[1] < BOSS_LANE[1] else "DOWN")
    pilot.walk_to(*BOSS_POST)


def gloam_moth(pilot: Pilot) -> None:
    for _ in range(BOSS_FRAMES):
        if not pilot.ram[BOSS_HP]:
            return
        if pilot.ram[MODE] != PLAY:
            pilot.playing()
            pilot.walk_to(BOSS_POST[0], 104)
        ready = not pilot.ram[WISP_FLYING] and not pilot.ram[WISP_COOLDOWN]
        if ready and pilot.ram[BOSS_MODE] == FEED:
            strike_boss(pilot)
        elif ready and not lit_count(pilot):
            strike_boss(pilot)
        else:
            pilot.walk_to(*BOSS_POST)
            pilot.press("", 1)
    raise RuntimeError(f"The Gloam Moth survived with {pilot.ram[BOSS_HP]} hp")


AREA_RUNS: tuple[Callable[[Pilot], None], ...] = (
    lamplit_hall,
    mirror_gallery,
    moth_garden,
    timber_forge,
    clockwork_spire,
    gloam_moth,
)


def full_run() -> Route:
    pilot = started()
    for run in AREA_RUNS:
        pilot.playing()
        run(pilot)
    pilot.wait_until(lambda ram: ram[MODE] == WIN, WIN_WAIT)
    pilot.press("", VICTORY_FRAMES)
    return compressed(pilot.presses)


def lit_count(pilot: Pilot) -> int:
    return bin(word(pilot.ram, LIT)).count("1")

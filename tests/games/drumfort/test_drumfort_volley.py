from pytest_bdd import given, scenarios, then, when

from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.codes import DEFEATED, FERROX, FUSE, NIBBLER, OUTRO, PLAY, SPARKER
from retrospeedlab.games.drumfort.drum import post
from retrospeedlab.games.drumfort.flow import enter_stage
from retrospeedlab.games.drumfort.modes import switch
from retrospeedlab.games.drumfort.roster import any_foes
from retrospeedlab.games.drumfort.stages import FINAL_LEVEL
from retrospeedlab.games.drumfort.tuning import DEFEATED_FRAMES
from retrospeedlab.games.shared.ram import set_word
from tests.games.drumfort.bench import lone_foe, press, started

scenarios("features/ferrox_falls_mid_volley.feature")

LANE = 2
SPARKER_COLUMN = 1
FUSE_COLUMN = 3
FERROX_X = 100
CREW_X = 120
LAST_HIT_POINT = 1


@given("Ferrox on its last hit point with a nibbler behind it in the lane", target_fixture="ram")
def ferrox_and_crew() -> bytearray:
    ram = started()
    ram[at.LEVEL] = FINAL_LEVEL
    enter_stage(ram)
    switch(ram, PLAY, 0)
    boss = lone_foe(ram, FERROX, LANE, FERROX_X)
    set_word(ram, boss + at.FOE_HP, LAST_HIT_POINT)
    lone_foe(ram, NIBBLER, LANE, CREW_X)
    return ram


def strike(ram: bytearray, kind: int, column: int, fuse_frames: int) -> None:
    gun = post(ram, LANE, column)
    ram[gun + at.DEFENDER_KIND], ram[gun + at.DEFENDER_AUX] = kind, fuse_frames
    press(ram, "", 1)


@when("a sparker in that lane zaps them both")
def zap(ram: bytearray) -> None:
    strike(ram, SPARKER, SPARKER_COLUMN, 0)


@when("a fuse in that lane blasts them both")
def blast(ram: bytearray) -> None:
    strike(ram, FUSE, FUSE_COLUMN, 1)


@then("Ferrox and its crew are gone")
def gone(ram: bytearray) -> None:
    assert not any_foes(ram)


@then("the game is won")
def won(ram: bytearray) -> None:
    press(ram, "", 1)
    assert ram[at.MODE] == DEFEATED
    press(ram, "", DEFEATED_FRAMES)
    assert ram[at.MODE] == OUTRO

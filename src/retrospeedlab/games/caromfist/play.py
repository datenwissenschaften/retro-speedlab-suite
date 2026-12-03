from retrospeedlab.games.caromfist.boss import step_boss
from retrospeedlab.games.caromfist.cargo import eat_snack
from retrospeedlab.games.caromfist.codes import PLAY
from retrospeedlab.games.caromfist.foes import update_foes
from retrospeedlab.games.caromfist.hero import update_hero
from retrospeedlab.games.caromfist.layout import ENGAGED, MODE
from retrospeedlab.games.caromfist.stage import at_boss
from retrospeedlab.games.caromfist.street import follow, update_lock


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    update_hero(ram, held, pressed)
    if ram[MODE] != PLAY:
        return
    follow(ram)
    eat_snack(ram)
    if not ram[ENGAGED]:
        return
    update_foes(ram)
    if ram[MODE] == PLAY and at_boss(ram):
        step_boss(ram)
    if ram[MODE] == PLAY:
        update_lock(ram)

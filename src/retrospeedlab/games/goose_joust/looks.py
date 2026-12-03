from dataclasses import dataclass

from retrospeedlab.games.goose_joust.codes import BELL, CHIMNEY, KEEP, POND, TIDE, WIND
from retrospeedlab.games.goose_joust.palette import BEAK, GOLD, LEAF, MIST, ROSE, SKY, STONE


@dataclass(slots=True, frozen=True)
class Look:
    accent: int
    motto: str
    halo: int | None


LOOKS = {
    POND: Look(LEAF, "THE DRAKES WANT A WORD", None),
    BELL: Look(GOLD, "JACKDAWS IN THE RAFTERS", MIST),
    WIND: Look(SKY, "HOLD ON TO YOUR HAT", None),
    CHIMNEY: Look(BEAK, "WARM AIR RISES. SO DO CROWS.", MIST),
    TIDE: Look(MIST, "THE TIDE IS COMING IN", STONE),
    KEEP: Look(ROSE, "THE QUEEN IS IN", None),
}

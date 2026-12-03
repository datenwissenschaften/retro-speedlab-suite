from dataclasses import dataclass

from retrospeedlab.games.scarabogey.compost import HEAP_HOLES
from retrospeedlab.games.scarabogey.grotto import GRAVEL_HOLES, GROTTO_HOLES
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.lawns import MOSSY_HOLES, ROSE_HOLES
from retrospeedlab.games.scarabogey.ponds import HERB_HOLES, LILY_HOLES


@dataclass(slots=True, frozen=True)
class Garden:
    name: str
    tagline: str
    holes: tuple[Hole, ...]


GARDENS = (
    Garden("MOSSY LAWN", "THE WALLS ARE ON YOUR SIDE", MOSSY_HOLES),
    Garden("ROSE BED", "ROSES BITE. HOP THEM WITH Z", ROSE_HOLES),
    Garden("LILY POND", "WATER COSTS A STROKE. HOP IT", LILY_HOLES),
    Garden("HERB TERRACE", "LET THE HILLS DO THE PUTTING", HERB_HOLES),
    Garden("GRAVEL WALK", "SAND GRABS. PEBBLES KICK", GRAVEL_HOLES),
    Garden("SUNKEN GROTTO", "DARK, DAMP AND ALL OF IT AT ONCE", GROTTO_HOLES),
    Garden("THE COMPOST HEAP", "THE GOLDEN CUP SITS ON THE ROT", HEAP_HOLES),
)

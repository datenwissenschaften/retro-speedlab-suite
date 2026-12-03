from functools import lru_cache

from retrospeedlab.games.quilt_night.codes import PATTERNS
from retrospeedlab.games.quilt_night.patterns import PAINTERS, night_cloth, paint
from retrospeedlab.games.quilt_night.tuning import FIELD_HEIGHT, FIELD_WIDTH

FABRIC_BANK = 2
BLOCK = 24
CLOTH_BANK = 0
CLOTH_SPOT = (0, 160)
CLOTH_TILE = 24
CLOTH_QUILTING = 12
TILE = 32
TILE_BLOCK = 16
MOSAIC_TOP = FIELD_HEIGHT + 4


@lru_cache(maxsize=1)
def field_fabric(pattern: int) -> int:
    paint(FABRIC_BANK, (0, 0), (FIELD_WIDTH, FIELD_HEIGHT), BLOCK, PAINTERS[pattern])
    return FABRIC_BANK


@lru_cache(maxsize=1)
def mosaic() -> int:
    for pattern in range(PATTERNS):
        paint(FABRIC_BANK, (pattern * TILE, MOSAIC_TOP), (TILE, TILE), TILE_BLOCK, PAINTERS[pattern])
    return FABRIC_BANK


def install_fabric() -> None:
    field_fabric.cache_clear()
    mosaic.cache_clear()
    paint(CLOTH_BANK, CLOTH_SPOT, (CLOTH_TILE, CLOTH_TILE), CLOTH_QUILTING, night_cloth)

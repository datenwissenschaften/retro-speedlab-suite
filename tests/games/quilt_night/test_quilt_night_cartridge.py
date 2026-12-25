from retrospeedlab.games.quilt_night import cartridge
from retrospeedlab.games.quilt_night.layout import PARTICLE_NEXT, QUILT_SPLITS, SPLIT_SIZE
from retrospeedlab.games.quilt_night.quilts import CAMPAIGN


def test_the_ram_layout_fits_the_cartridge() -> None:
    assert PARTICLE_NEXT < QUILT_SPLITS
    assert QUILT_SPLITS + len(CAMPAIGN) * SPLIT_SIZE <= cartridge.RAM_SIZE

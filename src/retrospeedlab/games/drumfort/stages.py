from dataclasses import dataclass

from retrospeedlab.games.drumfort import waves
from retrospeedlab.games.drumfort.codes import BULWARK, CORKER, FUSE, SPARKER, WINDER
from retrospeedlab.games.drumfort.waves import Wave


@dataclass(slots=True, frozen=True)
class Stage:
    name: str
    motto: str
    theme: int
    cards: tuple[int, ...]
    cogs: int
    first_rest: int
    rest: int
    waves: tuple[Wave, ...]


EARLY_CARDS = (WINDER, CORKER)
WALL_CARDS = (*EARLY_CARDS, BULWARK)
SPARK_CARDS = (*WALL_CARDS, SPARKER)
ALL_CARDS = (*SPARK_CARDS, FUSE)

STAGES = (
    Stage("Brass Meadow", "Wind the cogs. Cork the mites", 0, EARLY_CARDS, 200, 480, 600, waves.BRASS_MEADOW),
    Stage("Copper Orchard", "A wall is just a slow gun", 1, WALL_CARDS, 300, 480, 600, waves.COPPER_ORCHARD),
    Stage("Foundry Yard", "Helmets laugh at corks. Not sparks", 2, SPARK_CARDS, 400, 480, 600, waves.FOUNDRY_YARD),
    Stage("Moonlit Gears", "Skippers hop lanes. Turn with them", 3, ALL_CARDS, 450, 480, 600, waves.MOONLIT_GEARS),
    Stage("Gutter Storm", "Rain, rust and no time to wind", 4, ALL_CARDS, 500, 480, 540, waves.GUTTER_STORM),
    Stage("The Rust Heart", "Ferrox walks. Swing it all at him", 5, ALL_CARDS, 600, 480, 540, waves.RUST_HEART),
)
FINAL_LEVEL = len(STAGES) - 1

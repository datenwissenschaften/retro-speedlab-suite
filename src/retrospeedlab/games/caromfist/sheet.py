from dataclasses import dataclass

from retrospeedlab.games.caromfist import art, art_story
from retrospeedlab.games.caromfist.art import Rows, frame
from retrospeedlab.games.caromfist.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK, FONT_BANK = 0, 1
FONT = FontSheet(FONT_BANK, 0, 0)
BODY_WIDTH, BODY_HEIGHT = 20, 24
CRAB_WIDTH, CRAB_HEIGHT = 16, 12
BOSS_TOP = 96


@dataclass(slots=True, frozen=True)
class Placement:
    name: str
    x: int
    y: int
    rows: Rows

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)


def row_of(names: tuple[str, ...], frames: tuple[Rows, ...], y: int, width: int) -> tuple[Placement, ...]:
    return tuple(Placement(name, index * width, y, rows) for index, (name, rows) in enumerate(zip(names, frames)))


TAMSIN = row_of(
    ("Tamsin", "Tamsin walk", "Tamsin jab", "Tamsin launch", "Tamsin jump", "Tamsin kick", "Tamsin hurt"),
    (
        frame(art.TAMSIN_HEAD, art.TAMSIN_IDLE, art.LEGS_STAND),
        frame(art.TAMSIN_HEAD, art.TAMSIN_IDLE, art.LEGS_STRIDE),
        frame(art.TAMSIN_HEAD, art.TAMSIN_JAB, art.LEGS_STAND),
        frame(art.TAMSIN_HEAD, art.TAMSIN_LAUNCH, art.LEGS_STRIDE),
        frame(art.TAMSIN_HEAD, art.TAMSIN_IDLE, art.LEGS_TUCK),
        frame(art.TAMSIN_HEAD, art.TAMSIN_JAB, art.LEGS_KICK),
        frame(art.TAMSIN_HEAD, art.TAMSIN_HURT, art.LEGS_STRIDE),
    ),
    0,
    BODY_WIDTH,
)
DECKHAND = row_of(
    ("Deckhand", "Deckhand walk", "Deckhand windup", "Deckhand strike"),
    (
        frame(art.DECKHAND_HEAD, art.DECKHAND_IDLE, art.CREW_LEGS_STAND),
        frame(art.DECKHAND_HEAD, art.DECKHAND_IDLE, art.CREW_LEGS_STRIDE),
        frame(art.DECKHAND_HEAD, art.DECKHAND_WINDUP, art.CREW_LEGS_STAND),
        frame(art.DECKHAND_HEAD, art.DECKHAND_STRIKE, art.CREW_LEGS_STRIDE),
    ),
    BODY_HEIGHT,
    BODY_WIDTH,
)
HOOKMAN = row_of(
    ("Hookman", "Hookman walk", "Hookman windup", "Hookman strike"),
    (
        frame(art.HOOKMAN_HEAD, art.HOOKMAN_IDLE, art.LEGS_STAND),
        frame(art.HOOKMAN_HEAD, art.HOOKMAN_IDLE, art.LEGS_STRIDE),
        frame(art.HOOKMAN_HEAD, art.HOOKMAN_WINDUP, art.LEGS_STAND),
        frame(art.HOOKMAN_HEAD, art.HOOKMAN_STRIKE, art.LEGS_STRIDE),
    ),
    BODY_HEIGHT * 2,
    BODY_WIDTH,
)
CLACKER = row_of(
    ("Clacker", "Clacker walk", "Clacker windup"),
    (
        frame(art.CLACKER_TOP, art.CLACKER_SHELL, art.CLACKER_LEGS_A),
        frame(art.CLACKER_TOP, art.CLACKER_SHELL, art.CLACKER_LEGS_B),
        frame(art.CLACKER_RAISED, art.CLACKER_SHELL, art.CLACKER_LEGS_A),
    ),
    BODY_HEIGHT * 3,
    CRAB_WIDTH,
)
SMALL_TOP = BODY_HEIGHT * 3
PLACEMENTS = (
    *TAMSIN,
    *DECKHAND,
    *HOOKMAN,
    *CLACKER,
    Placement("Heart", 48, SMALL_TOP, art.HEART),
    Placement("Tamsin icon", 56, SMALL_TOP, art.FACE),
    Placement("Fish", 64, SMALL_TOP, art.FISH),
    Placement("Crate", 80, SMALL_TOP, art.CRATE),
    Placement("Ballast", 96, SMALL_TOP, art.BALLAST),
    Placement("Bruiser", 0, BOSS_TOP, frame(art.BRUISER_HEAD, art.BRUISER_ARMS_DOWN, art.BRUISER_LEGS)),
    Placement("Bruiser windup", 28, BOSS_TOP, frame(art.BRUISER_RAISED_HEAD, art.BRUISER_ARMS_UP, art.BRUISER_LEGS)),
    Placement("Crabhulk", 56, BOSS_TOP, art.CRABHULK),
    Placement("Ma Fry", 112, SMALL_TOP, art_story.MA_FRY),
    Placement("Ma plays", 132, SMALL_TOP, art_story.MA_PLAYS),
)
BY_NAME = {placement.name: placement for placement in PLACEMENTS}
SPRITES = {
    placement.name: (SPRITE_BANK, placement.x, placement.y, placement.width, placement.height)
    for placement in PLACEMENTS
}


def spot(name: str) -> Placement:
    return BY_NAME[name]


def install_sheet() -> None:
    for placement in PLACEMENTS:
        stamp(SPRITE_BANK, placement.x, placement.y, placement.rows, LEGEND)
    install_font(FONT)

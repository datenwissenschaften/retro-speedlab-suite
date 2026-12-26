from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import QUAY_Y
from retrospeedlab.games.sluicewell.cast import PROP, WALK
from retrospeedlab.games.sluicewell.homecoming import FRONT_DOOR_OPENS, lab_front, through
from retrospeedlab.games.sluicewell.nightfall import dark_deck, flood_gate, whistle

GATE_OPEN = Shot(
    180,
    flood_gate,
    (),
    ("GATE OPEN!", "THE WATER ROARS DOWN THE WEIR."),
    "T100 Q100 @3 V100 O2 @ENV1{127,100,40} C1",
)
HOME_MOVES = (Move(WALK, 6, (-8, QUAY_Y), (128, QUAY_Y), 0, FRONT_DOOR_OPENS, 0, False, PROP),)
WAITING = Shot(
    190,
    dark_deck,
    (),
    ("ON THE BARGE, DOT HUGS BISCUIT.", "SHE CANNOT SEE THE LOCK FOR RAIN."),
    "T120 Q100 @0 V24 O3 R4 E2",
)
WHISTLE = Shot(
    200,
    whistle,
    (),
    ("THEN, OVER THE RAIN, A WHISTLE.", "WREN'S KETTLE. COME THROUGH!"),
    "T240 Q100 @1 V30 O6 L64 C",
)
HOMECOMING = Shot(
    190,
    lab_front,
    HOME_MOVES,
    ("BISCUIT IS DRY. DOT IS HOME.", "SIX LOCKS DOWN. KETTLE ON, WREN."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 L32 C",
)
OUTRO = Cutscene(
    (
        GATE_OPEN,
        WAITING,
        WHISTLE,
        Shot(
            220,
            through,
            (),
            ("THE BARGE IS THROUGH.", "DOT TOSSES WREN A TIN OF THE GOOD TEA."),
            "T200 Q100 @3 V56 O4 @ENV1{80,20,0} C4",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)

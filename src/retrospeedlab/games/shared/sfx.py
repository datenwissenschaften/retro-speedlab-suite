import pyxel

COMMON_EFFECTS = {
    "jump": "T240 Q100 @2 V96 O3 @ENV1{127,2,64} @GLI1{1600,6} L32 C8",
    "coin": "T240 Q100 @1 V80 O5 L32 B>E8",
    "hurt": "T240 Q100 @2 V112 O3 @GLI1{-1200,8} L16 C<G8",
    "explosion": "T240 Q100 @3 V120 O3 @ENV1{127,24,0} C4",
    "select": "T240 Q100 @1 V72 O5 L32 CG",
    "power": "T240 Q100 @1 V88 O4 L32 CEG>CEG>C8",
    "thud": "T240 Q100 @3 V112 O1 @ENV1{127,8,0} C8",
}


def load_effect(slot: int, name: str) -> None:
    pyxel.sounds[slot].mml(COMMON_EFFECTS[name])

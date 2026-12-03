BUTTON_NAMES = ("B", None, "SELECT", "START", "UP", "DOWN", "LEFT", "RIGHT", "A")
BUTTON_COUNT = len(BUTTON_NAMES)

B = 1 << 0
A = 1 << 1
START = 1 << 2
SELECT = 1 << 3
UP = 1 << 4
DOWN = 1 << 5
LEFT = 1 << 6
RIGHT = 1 << 7
BEGIN = START | A

BITS_BY_NAME = {"B": B, "A": A, "START": START, "SELECT": SELECT, "UP": UP, "DOWN": DOWN, "LEFT": LEFT, "RIGHT": RIGHT}
SLOT_BITS = tuple(0 if name is None else BITS_BY_NAME[name] for name in BUTTON_NAMES)


def pad_bits(buttons: tuple[bool, ...]) -> int:
    if len(buttons) != BUTTON_COUNT:
        raise ValueError(f"Expected {BUTTON_COUNT} buttons, got {len(buttons)}")
    return sum(bit for bit, held in zip(SLOT_BITS, buttons) if held)


def buttons_of(names: str) -> tuple[bool, ...]:
    held = {name for name in names.split("+") if name}
    unknown = held - set(BITS_BY_NAME)
    if unknown:
        raise ValueError(f"Unknown buttons: {sorted(unknown)}")
    return tuple(name in held for name in BUTTON_NAMES)

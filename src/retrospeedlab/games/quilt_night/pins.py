from retrospeedlab.games.quilt_night.cloth import Point, interior
from retrospeedlab.games.quilt_night.layout import PIN_ALIVE, PIN_COLUMN, PIN_ROW, PIN_SIZE, PIN_SLOTS, PINS
from retrospeedlab.games.shared.ram import Memory


def pin_base(slot: int) -> int:
    return PINS + slot * PIN_SIZE


def place_pins(ram: bytearray, pins: tuple[Point, ...]) -> None:
    if len(pins) > PIN_SLOTS:
        raise ValueError(f"A quilt holds at most {PIN_SLOTS} pins, not {len(pins)}")
    ram[PINS : PINS + PIN_SLOTS * PIN_SIZE] = bytes(PIN_SLOTS * PIN_SIZE)
    for slot, (column, row) in enumerate(pins):
        base = pin_base(slot)
        ram[base + PIN_ALIVE], ram[base + PIN_COLUMN], ram[base + PIN_ROW] = 1, column, row


def standing_pins(ram: Memory) -> list[Point]:
    return [
        (ram[pin_base(slot) + PIN_COLUMN], ram[pin_base(slot) + PIN_ROW])
        for slot in range(PIN_SLOTS)
        if ram[pin_base(slot) + PIN_ALIVE]
    ]


def pinned(ram: Memory, point: Point) -> bool:
    return point in standing_pins(ram)


def yank_pins(ram: bytearray) -> list[Point]:
    yanked: list[Point] = []
    for slot in range(PIN_SLOTS):
        base = pin_base(slot)
        point = ram[base + PIN_COLUMN], ram[base + PIN_ROW]
        if ram[base + PIN_ALIVE] and not interior(ram, point):
            ram[base + PIN_ALIVE] = 0
            yanked.append(point)
    return yanked

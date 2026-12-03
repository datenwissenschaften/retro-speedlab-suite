from retrospeedlab.engine.cartridge import BUTTONS

FRAME_BUTTONS = tuple(index for index, name in enumerate(BUTTONS) if name is not None)


def packed(buttons: tuple[bool, ...]) -> int:
    return sum(1 << bit for bit, slot in enumerate(FRAME_BUTTONS) if buttons[slot])


def unpacked(frame: int) -> tuple[bool, ...]:
    pressed = [False] * len(BUTTONS)
    for bit, slot in enumerate(FRAME_BUTTONS):
        pressed[slot] = bool(frame >> bit & 1)
    return tuple(pressed)

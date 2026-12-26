import pyxel

from retrospeedlab.games.cinderhook.palette import BONE, GOLD, GREEN, NIGHT, PLUM, RED

NOTE_RISE = 50
BURST_LIFE = 60
FLASH, FADE, SPOKE = 5, 20, 24


def bloom(spot_at: tuple[int, int], age: int, reach: int, colors: tuple[int, int]) -> None:
    if not 0 <= age < BURST_LIFE:
        return
    x, y = spot_at
    if age < FLASH:
        pyxel.circ(x, y, FLASH - age, BONE)
    if age > BURST_LIFE - FADE:
        pyxel.dither((BURST_LIFE - age) / FADE)
    out, fall = min(reach, age * 3), age * age // 150
    for spoke in range(0, 360, SPOKE):
        dx, dy = pyxel.cos(spoke), pyxel.sin(spoke)
        inner = max(0, out - 7)
        pyxel.line(x + dx * inner, y + dy * inner + fall, x + dx * out, y + dy * out + fall, colors[spoke // SPOKE % 2])
    pyxel.dither(1.0)


def note(x: int, y: int, color: int) -> None:
    pyxel.circ(x, y, 1, color)
    pyxel.line(x + 1, y, x + 1, y - 5, color)
    pyxel.line(x + 1, y - 5, x + 3, y - 3, color)


def notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for count in range(since // every + 1):
        rise = since - count * every
        if rise < NOTE_RISE:
            sway = round(pyxel.sin(rise * 6 + count * 70) * 5)
            note(x + sway + (count % 3 - 1) * 6, y - rise, (GREEN, BONE, GOLD)[count % 3])


def clock_face(x: int, y: int, radius: int, minute: int) -> None:
    pyxel.circ(x, y, radius + 2, PLUM)
    pyxel.circ(x, y, radius, BONE)
    for hour in range(12):
        pyxel.pset(x + pyxel.cos(hour * 30) * (radius - 2), y + pyxel.sin(hour * 30) * (radius - 2), NIGHT)
    hand = minute * 6 - 90
    pyxel.line(x, y, x + pyxel.cos(hand) * (radius - 3), y + pyxel.sin(hand) * (radius - 3), NIGHT)
    hour_hand = (660 + minute) // 2 - 90
    pyxel.line(x, y, x + pyxel.cos(hour_hand) * (radius // 2), y + pyxel.sin(hour_hand) * (radius // 2), RED)

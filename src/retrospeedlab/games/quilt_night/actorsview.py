import pyxel

from retrospeedlab.games.quilt_night.codes import BOBBIN, CONFETTI, FEATHER, FLUFF, MOTH, QUEEN, SNARL, SPARKLE, STAR
from retrospeedlab.games.quilt_night.draw import centered_sprite, label, sprite
from retrospeedlab.games.quilt_night.fliers import flier_spot, live_fliers, snarl_links
from retrospeedlab.games.quilt_night.layout import (
    FLIER_FLAP,
    FLIER_KIND,
    FRAME,
    GAINED,
    PARTICLE_KIND,
    PARTICLE_LIFE,
    PARTICLE_SIZE,
    PARTICLE_SLOTS,
    PARTICLE_X,
    PARTICLE_Y,
    PARTICLES,
    POPUP_TIMER,
    POPUP_X,
    POPUP_Y,
    REELING,
    SAFE_TIMER,
    SNARL_NEXT,
    SNIP_X,
    SNIP_Y,
    STILL,
    STITCHING,
)
from retrospeedlab.games.quilt_night.needle import needle_spot
from retrospeedlab.games.quilt_night.palette import (
    CREAM,
    GOLD,
    INK,
    MOON,
    OCHRE,
    PLUM,
    ROSE,
    RUST,
    SAGE,
    SILVER,
    SKY,
    SLATE,
    TEAL,
)
from retrospeedlab.games.quilt_night.pins import standing_pins
from retrospeedlab.games.quilt_night.snips import pacing_snips
from retrospeedlab.games.quilt_night.stitch import fray_progress, pixels, stitch_points
from retrospeedlab.games.quilt_night.tuning import CELLS, FIELD_LEFT, FIELD_TOP, FIELD_WIDTH, FRAY_DELAY, POPUP_FRAMES
from retrospeedlab.games.shared.font import text_width
from retrospeedlab.games.shared.ram import Memory, word

Spot = tuple[int, int]
PIN_HEADS = (ROSE, GOLD, SKY, SAGE, PLUM, CREAM, OCHRE, TEAL, ROSE)
CONFETTI_COLORS = (ROSE, GOLD, SKY, SAGE, CREAM)
FLAP_EVERY = 6
SNIP_EVERY = 8
SAFE_BLINK = 4
POPUP_RISE = 12
POPUP_GAP = 6
POPUP_LIFT = 12
PERMILLE = 1000


def screen(spot: Spot) -> Spot:
    return FIELD_LEFT + spot[0], FIELD_TOP + spot[1]


def thread_spots(ram: Memory) -> list[Spot]:
    return [screen(pixels(point)) for point in stitch_points(ram)] + [screen(needle_spot(ram))]


def fray_spot(spots: list[Spot], burned: int) -> tuple[int, Spot]:
    for index, (start, end) in enumerate(zip(spots, spots[1:])):
        length = abs(end[0] - start[0]) + abs(end[1] - start[1])
        if burned <= length:
            step = (end[0] > start[0]) - (end[0] < start[0]), (end[1] > start[1]) - (end[1] < start[1])
            return index, (start[0] + step[0] * burned, start[1] + step[1] * burned)
        burned -= length
    return len(spots) - 1, spots[-1]


def draw_stitch(ram: Memory) -> None:
    if not ram[STITCHING]:
        return
    spots = thread_spots(ram)
    color = OCHRE if ram[REELING] else RUST
    for start, end in zip(spots, spots[1:]):
        pyxel.line(*start, *end, color)
    for x, y in spots[:-1]:
        pyxel.pset(x, y, CREAM)
    burned = fray_progress(ram)
    if not burned and ram[STILL] <= FRAY_DELAY:
        return
    index, spark = fray_spot(spots, burned)
    for start, end in zip(spots[: index + 1], [*spots[1 : index + 1], spark]):
        pyxel.line(*start, *end, SLATE)
    pyxel.circ(*spark, 1 + ram[FRAME] // 2 % 2, GOLD if ram[FRAME] % 4 < 2 else OCHRE)


def draw_needle(ram: Memory) -> None:
    if ram[SAFE_TIMER] and ram[FRAME] // SAFE_BLINK % 2:
        return
    x, y = screen(needle_spot(ram))
    ring = RUST if ram[STITCHING] else CREAM
    pyxel.circb(x, y, 3 + ram[FRAME] // 16 % 2, ring)
    pyxel.line(x + 1, y, x + 8, y - 7, INK)
    pyxel.line(x, y, x + 7, y - 7, SILVER)
    pyxel.line(x + 1, y - 2, x + 6, y - 7, MOON)
    pyxel.rectb(x + 6, y - 9, 3, 3, SILVER)
    pyxel.pset(x, y, CREAM)


def draw_snarl(ram: Memory, head: Spot) -> None:
    links = snarl_links(ram)
    start = ram[SNARL_NEXT]
    ordered = [screen(links[(start + index) % len(links)]) for index in range(len(links))] + [screen(head)]
    for index, (first, second) in enumerate(zip(ordered, ordered[1:])):
        pyxel.line(first[0], first[1] + 1, second[0], second[1] + 1, INK)
        pyxel.line(*first, *second, OCHRE if index % 2 else RUST)
        pyxel.line(first[0] + 1, first[1], second[0] + 1, second[1], OCHRE if index % 2 else RUST)
    for x, y in ordered[::3]:
        pyxel.pset(x, y, GOLD)
    pyxel.circ(*screen(head), 2, GOLD)
    pyxel.pset(*screen(head), CREAM)


def draw_fliers(ram: Memory) -> None:
    for base in live_fliers(ram):
        kind, spot = ram[base + FLIER_KIND], flier_spot(ram, base)
        flap = ram[base + FLIER_FLAP] // FLAP_EVERY % 2
        x, y = screen(spot)
        if kind == MOTH:
            centered_sprite("Moth open" if flap else "Moth shut", x, y)
        elif kind == QUEEN:
            centered_sprite("Queen open" if flap else "Queen shut", x, y)
        elif kind == BOBBIN:
            centered_sprite("Bobbin" if flap else "Bobbin rolled", x, y)
        elif kind == SNARL:
            draw_snarl(ram, spot)


def draw_snips(ram: Memory) -> None:
    shut = ram[FRAME] // SNIP_EVERY % 2
    for base in pacing_snips(ram):
        x, y = screen((ram[base + SNIP_X], ram[base + SNIP_Y]))
        centered_sprite("Snips shut" if shut else "Snips open", x, y)


def draw_pins(ram: Memory) -> None:
    for index, point in enumerate(standing_pins(ram)):
        x, y = screen(pixels(point))
        pyxel.pal(ROSE, PIN_HEADS[index % len(PIN_HEADS)])
        sprite("Pin", x - 2, y - 6)
        pyxel.pal()


def draw_particles(ram: Memory) -> None:
    for slot in range(PARTICLE_SLOTS):
        base = PARTICLES + slot * PARTICLE_SIZE
        life = ram[base + PARTICLE_LIFE]
        if not life:
            continue
        kind, x, y = ram[base + PARTICLE_KIND], ram[base + PARTICLE_X], ram[base + PARTICLE_Y]
        if kind == SPARKLE:
            pyxel.pset(x, y, GOLD if life % 4 < 2 else CREAM)
            pyxel.pset(x + 1, y, GOLD)
        elif kind == STAR:
            pyxel.line(x - 1, y, x + 1, y, GOLD)
            pyxel.line(x, y - 1, x, y + 1, GOLD)
        elif kind == FEATHER:
            pyxel.line(x, y, x + 1, y + 1, MOON)
        elif kind == FLUFF:
            pyxel.rect(x, y, 2, 2, CREAM)
        elif kind == CONFETTI:
            pyxel.rect(x, y, 2, 2, CONFETTI_COLORS[(slot + life // 4) % len(CONFETTI_COLORS)])


def draw_popup(ram: Memory) -> None:
    timer = ram[POPUP_TIMER]
    if not timer:
        return
    permille = word(ram, GAINED) * PERMILLE // CELLS
    text = f"+{permille // 10}.{permille % 10}%"
    rise = (POPUP_FRAMES - timer) * POPUP_RISE // POPUP_FRAMES
    x, y = screen((ram[POPUP_X], ram[POPUP_Y]))
    width = text_width(text, 1)
    left = x + POPUP_GAP if x + POPUP_GAP + width < FIELD_LEFT + FIELD_WIDTH else x - POPUP_GAP - width
    top = y - POPUP_LIFT - rise if y - POPUP_LIFT - POPUP_RISE > FIELD_TOP else y + POPUP_GAP + rise
    label(left, top, text, GOLD, 1)


def draw_actors(ram: Memory) -> None:
    draw_pins(ram)
    draw_stitch(ram)
    draw_fliers(ram)
    draw_snips(ram)
    draw_needle(ram)
    draw_particles(ram)
    draw_popup(ram)

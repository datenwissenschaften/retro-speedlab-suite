from retrospeedlab.games.hailward.beamview import draw_beam, draw_lens
from retrospeedlab.games.hailward.coasts import COASTS
from retrospeedlab.games.hailward.land import draw_ground, draw_lighthouse, draw_village
from retrospeedlab.games.hailward.props import draw_props
from retrospeedlab.games.hailward.sea import draw_glitter, draw_sea
from retrospeedlab.games.hailward.sky import draw_front_clouds, draw_rain, draw_sky
from retrospeedlab.games.hailward.trig import direction
from retrospeedlab.games.hailward.tuning import SPREADS


def draw_backdrop(coast: int, clock: int, wind: int) -> None:
    draw_sky(COASTS[coast], clock, wind)
    draw_front_clouds(clock, wind)
    draw_sea(clock, wind)
    draw_props(COASTS[coast].prop, clock)


def draw_light(angle: int, focus: int, flash: int, clock: int) -> None:
    dx, dy = direction(angle)
    draw_beam(angle, focus, flash)
    draw_glitter(dx, dy, SPREADS[focus], clock)


def draw_shore(coast: int, mask: int, flash: int, lamp: bool) -> None:
    draw_ground(COASTS[coast])
    draw_village(COASTS[coast], mask, flash)
    draw_lighthouse(lamp)


def draw_weather(coast: int, angle: int, focus: int, clock: int, wind: int) -> None:
    draw_lens(angle, focus, clock)
    draw_rain(COASTS[coast].rain, clock, wind)

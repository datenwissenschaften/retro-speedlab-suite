from math import isqrt

from retrospeedlab.games.saltskid.camera import follow_camera
from retrospeedlab.games.saltskid.codes import BUMP, SPRAY
from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.effects import particle, signal
from retrospeedlab.games.saltskid.geometry import Track, beside, heading
from retrospeedlab.games.saltskid.handling import fill_sail, fire_sail, steer, throttle, wind_push
from retrospeedlab.games.saltskid.layout import (
    PLACE,
    RACE_STATE,
    RACE_STATE_END,
    RIVAL_HEADING,
    RIVAL_SPEED,
    WIND_ANGLE,
    WIND_POWER,
)
from retrospeedlab.games.saltskid.motion import follow_track, glide, land, leap, open_at
from retrospeedlab.games.saltskid.rivals import (
    active_slots,
    drive_rival,
    grid_node,
    place_rivals,
    rival_base,
    rival_views,
)
from retrospeedlab.games.saltskid.skiff import Skiff, load_skiff, store_skiff
from retrospeedlab.games.saltskid.spray import spray
from retrospeedlab.games.saltskid.stage import course_of, field_now, track_now
from retrospeedlab.games.saltskid.terrain import Field, kind_at
from retrospeedlab.games.saltskid.trig import STEP_SHIFT
from retrospeedlab.games.saltskid.tuning import BUMP_FRAMES, NODE_UNITS, SKIFF_RADIUS, SUBPIXELS
from retrospeedlab.games.shared.pad import B
from retrospeedlab.games.shared.ram import set_word, word

PLAYER_LANE = 9
LANE_BASE = 24
CENTRE = SUBPIXELS // 2
TOUCH = 2 * SKIFF_RADIUS
BUMP_SHIFT = 3


def grid_skiff(course: Course, track: Track) -> Skiff:
    start = grid_node(len(course.rivals))
    x, y = beside(track, start, PLAYER_LANE * course.half_width // LANE_BASE)
    angle = heading(track, start)
    return Skiff(
        x=x * SUBPIXELS + CENTRE,
        y=y * SUBPIXELS + CENTRE,
        heading=angle,
        travel=angle,
        speed=0,
        charge=0,
        boost=0,
        air=0,
        air_total=0,
        drifting=0,
        node=start,
        progress=start * NODE_UNITS,
        bump=0,
        sail=0,
    )


def begin_race(ram: bytearray) -> None:
    ram[RACE_STATE:RACE_STATE_END] = bytes(RACE_STATE_END - RACE_STATE)
    course, track = course_of(ram), track_now(ram)
    place_rivals(ram, course, track)
    skiff = grid_skiff(course, track)
    store_skiff(ram, skiff)
    follow_camera(ram, course, skiff, True)
    ram[PLACE] = len(course.rivals)


def bump(ram: bytearray, skiff: Skiff, field: Field) -> None:
    if skiff.air:
        return
    for view in rival_views(ram):
        dx, dy = skiff.px - view.x, skiff.py - view.y
        squared = dx * dx + dy * dy
        if squared >= TOUCH * TOUCH:
            continue
        if not squared:
            dx, dy, squared = 0, 1, 1
        distance = isqrt(squared) or 1
        push = TOUCH - distance
        x, y = skiff.x + dx * push * SUBPIXELS // distance, skiff.y + dy * push * SUBPIXELS // distance
        if open_at(field, x, y):
            skiff.x, skiff.y = x, y
        if skiff.bump:
            continue
        skiff.speed -= skiff.speed >> BUMP_SHIFT
        base = rival_base(view.slot)
        rival_speed = word(ram, base + RIVAL_SPEED)
        set_word(ram, base + RIVAL_SPEED, rival_speed - (rival_speed >> BUMP_SHIFT))
        signal(ram, BUMP)
        particle(ram, (skiff.px + view.x) // 2, (skiff.py + view.y) // 2, SPRAY)
        skiff.bump = BUMP_FRAMES


def sail(ram: bytearray, skiff: Skiff, held: int, released: int, wind: int, kind: int) -> None:
    land(ram, skiff)
    if not skiff.air:
        steer(skiff, held, kind)
        throttle(skiff, held, kind, wind)
        fill_sail(ram, skiff, kind)
    if released & B:
        fire_sail(ram, skiff)


def race_frame(ram: bytearray, held: int, released: int) -> None:
    course, track, field = course_of(ram), track_now(ram), field_now(ram)
    skiff = load_skiff(ram)
    wind_angle, wind_power = ram[WIND_ANGLE] << STEP_SHIFT, ram[WIND_POWER]
    kind = kind_at(field, skiff.px, skiff.py)
    sail(ram, skiff, held, released, wind_push(skiff.heading, wind_angle, wind_power), kind)
    glide(ram, skiff, field)
    leap(ram, skiff, kind_at(field, skiff.px, skiff.py))
    follow_track(skiff, track)
    skiff.bump = max(0, skiff.bump - 1)
    spray(ram, skiff, kind)
    finish = course.laps * track.lap_units()
    for slot in active_slots(ram):
        facing = ram[rival_base(slot) + RIVAL_HEADING] << STEP_SHIFT
        drive_rival(ram, course, track, slot, wind_push(facing, wind_angle, wind_power) >> 1, finish)
    bump(ram, skiff, field)
    store_skiff(ram, skiff)
    follow_camera(ram, course, skiff, False)

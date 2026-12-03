from dataclasses import dataclass
from functools import cache

from retrospeedlab.games.scarabogey.ball import Ball, resting
from retrospeedlab.games.scarabogey.codes import HAZARDS
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.physics import DROWNED, ROLLING, SANK, roll
from retrospeedlab.games.scarabogey.reach import UNREACHED, flow_distance
from retrospeedlab.games.scarabogey.shot import shot_speed
from retrospeedlab.games.scarabogey.trig import UNIT_SHIFT, cosine, sine
from retrospeedlab.games.scarabogey.tuning import (
    BOING_FRAMES,
    DIRECTIONS,
    HOP_FRAMES,
    POWER_MAX,
    POWER_STEP,
    ROLL_LIMIT,
    SUBPIXEL_SHIFT,
    TILE_SHIFT,
)

NO_HOP = -1
LEADS = (NO_HOP, 6, 14)
COARSE_HEADINGS = range(0, DIRECTIONS, 16)
COARSE_PULLS = range(4, POWER_MAX // POWER_STEP + 1, 4)
PULL_SPREAD = 2
FINE_SPREAD = range(-12, 13, 2)
KEEP = 6
STROKE_FRAMES = 150
TILE_FRAMES = 20
DROWNED_FRAMES = 10_000
TURNS = (9, 8, 7, 1)
HALF_TURN = DIRECTIONS // 2


@dataclass(slots=True, frozen=True)
class Shot:
    heading: int
    pulls: int
    lead: int


@dataclass(slots=True, frozen=True)
class Flight:
    outcome: int
    ball: Ball
    frames: int
    hop_frame: int


@cache
def turn_frames(distance: int) -> tuple[int, ...]:
    if distance == 0:
        return ()
    options = [(step, turn_frames(distance - step)) for step in TURNS if step <= distance]
    step, rest = min(options, key=lambda option: len(option[1]))
    return (step, *rest)


def turn_presses(start: int, end: int) -> list[str]:
    signed = (end - start + HALF_TURN) % DIRECTIONS - HALF_TURN
    names = {9: "RIGHT+DOWN", 8: "RIGHT", 7: "RIGHT+UP", 1: "DOWN"}
    if signed < 0:
        names = {9: "LEFT+UP", 8: "LEFT", 7: "LEFT+DOWN", 1: "UP"}
    return [names[step] for step in turn_frames(abs(signed))]


def hazard_ahead(hole: Hole, ball: Ball, lead: int) -> bool:
    speed = ball.speed()
    if not speed:
        return False
    x = ball.px + ball.vx * lead // speed
    y = ball.py + ball.vy * lead // speed
    return hole.kind_at(x, y) in HAZARDS


def fly(hole: Hole, x: int, y: int, shot: Shot) -> Flight:
    ball = resting(x, y)
    speed = shot_speed(shot.pulls * POWER_STEP)
    ball.vx, ball.vy = cosine(shot.heading) * speed >> UNIT_SHIFT, sine(shot.heading) * speed >> UNIT_SHIFT
    hop_frame = NO_HOP
    for frame in range(ROLL_LIMIT + HOP_FRAMES + BOING_FRAMES):
        if shot.lead != NO_HOP and hop_frame == NO_HOP and not ball.air and hazard_ahead(hole, ball, shot.lead):
            ball.air, ball.hopped, hop_frame = HOP_FRAMES, 1, frame
        outcome, _ = roll(hole, ball)
        if outcome != ROLLING:
            return Flight(outcome, ball, frame + 1, hop_frame)
    raise RuntimeError("A ball rolled past the roll limit")


def cost(hole: Hole, heading: int, shot: Shot, flight: Flight) -> int:
    frames = len(turn_presses(heading, shot.heading)) + shot.pulls + 2 + flight.frames
    if flight.outcome == SANK:
        return frames
    if flight.outcome == DROWNED:
        return frames + DROWNED_FRAMES
    left = flow_distance(
        hole, flight.ball.x >> (SUBPIXEL_SHIFT + TILE_SHIFT), flight.ball.y >> (SUBPIXEL_SHIFT + TILE_SHIFT)
    )
    return frames + STROKE_FRAMES + (DROWNED_FRAMES if left == UNREACHED else left * TILE_FRAMES)


def scored(hole: Hole, x: int, y: int, heading: int, shots: list[Shot]) -> list[tuple[int, Shot, Flight]]:
    flights = [(shot, fly(hole, x, y, shot)) for shot in shots]
    return sorted(((cost(hole, heading, shot, flight), shot, flight) for shot, flight in flights), key=lambda r: r[0])


def refined(best: list[tuple[int, Shot, Flight]]) -> list[Shot]:
    return [
        Shot((shot.heading + spread) % DIRECTIONS, pulls, lead)
        for _, shot, _ in best
        for spread in FINE_SPREAD
        for pulls in range(max(1, shot.pulls - PULL_SPREAD), min(POWER_MAX // POWER_STEP, shot.pulls + PULL_SPREAD) + 1)
        for lead in LEADS
    ]


def plan(hole: Hole, x: int, y: int, heading: int) -> tuple[Shot, Flight]:
    coarse = [Shot(aim, pulls, lead) for aim in COARSE_HEADINGS for pulls in COARSE_PULLS for lead in LEADS[:2]]
    best = scored(hole, x, y, heading, coarse)[:KEEP]
    _, shot, flight = scored(hole, x, y, heading, refined(best))[0]
    return shot, flight


def shot_presses(heading: int, shot: Shot, flight: Flight) -> list[str]:
    presses = [*turn_presses(heading, shot.heading), "A", *([""] * shot.pulls), "A"]
    if flight.hop_frame != NO_HOP:
        presses += [""] * flight.hop_frame + ["B"]
    return presses

from dataclasses import dataclass
from itertools import chain


@dataclass(slots=True, frozen=True)
class Spawn:
    distance: int
    kind: int
    x: int
    param: int


Wave = tuple[Spawn, ...]
LEFT_SIDE, RIGHT_SIDE = -16, 272


def at(distance: int, kind: int, xs: tuple[int, ...], param: int) -> Wave:
    return tuple(Spawn(distance, kind, x, param) for x in xs)


def stagger(distance: int, kind: int, xs: tuple[int, ...], gap: int, param: int) -> Wave:
    return tuple(Spawn(distance + index * gap, kind, x, param) for index, x in enumerate(xs))


def trail(distance: int, kind: int, x: int, count: int, gap: int, param: int) -> Wave:
    return stagger(distance, kind, (x,) * count, gap, param)


def schedule(*waves: Wave) -> Wave:
    return tuple(sorted(chain.from_iterable(waves), key=lambda spawn: spawn.distance))


def vee(distance: int, kind: int, centre: int, arms: int, spacing: int, depth: int, param: int) -> Wave:
    tip = (Spawn(distance, kind, centre, param),)
    wings = (
        Spawn(distance + arm * depth, kind, centre + side * arm * spacing, param)
        for arm in range(1, arms + 1)
        for side in (-1, 1)
    )
    return tip + tuple(wings)

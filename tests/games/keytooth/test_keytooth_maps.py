import pytest

from retrospeedlab.games.keytooth.floors import FLOORS
from retrospeedlab.games.keytooth.reach import lanes_joined
from retrospeedlab.games.keytooth.shapes import SHAPES
from tests.games.keytooth.maps import locks_on_cheapest_route, map_problems

CHEAPEST_LOCKS = (0, 0, 0, 0, 2, 0)


@pytest.mark.parametrize("shape", range(len(SHAPES)))
def test_every_room_shape_joins_all_four_doors(shape: int) -> None:
    assert lanes_joined(shape)


@pytest.mark.parametrize("floor", range(len(FLOORS)))
def test_every_campaign_floor_is_whole_and_fair(floor: int) -> None:
    assert map_problems(FLOORS[floor]) == []


def test_the_cheapest_road_down_each_floor_costs_the_planned_teeth() -> None:
    assert tuple(locks_on_cheapest_route(plan) for plan in FLOORS) == CHEAPEST_LOCKS


def test_only_the_last_floor_ends_in_the_lockwarden() -> None:
    bosses = [any(room is not None and room.boss for room in plan.rooms) for plan in FLOORS]

    assert bosses == [False] * (len(FLOORS) - 1) + [True]

import pytest

from retrospeedlab.search.environment.levels import Levels, level_map
from retrospeedlab.search.states.state import State
from tests.search.fakes import FakeRam


class Menu(State[FakeRam]):
    pass


class Eat(State[FakeRam]):
    pass


class Door(State[FakeRam]):
    pass


class Next(State[FakeRam]):
    pass


STATES = (Menu, Eat, Door, Next)
LEVELS = (("Level 1", (Eat, Door)),)


def test_a_level_maps_to_its_states():
    assert level_map(LEVELS, STATES) == {"Level 1": ("Eat", "Door")}


@pytest.mark.parametrize(
    ("levels", "message"),
    [
        ((("Eat", (Door,)),), "name of a state"),
        ((("Level 1", (Eat, Menu)),), "follow each other"),
        ((("Level 1", ()),), "must be one of"),
    ],
)
def test_levels_must_name_neighbouring_states(levels: Levels, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        level_map(levels, STATES)

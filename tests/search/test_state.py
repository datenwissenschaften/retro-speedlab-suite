from dataclasses import dataclass

import pytest

from retrospeedlab.search.ram import RamInfo
from retrospeedlab.search.states.state import State


@dataclass
class _FakeRam(RamInfo):
    value: int = 0


class _Idle(State[_FakeRam]):
    goal = "Wait"


class _Aimless(State[_FakeRam]):
    pass


class _Counting(State[_FakeRam]):
    goal = "Count"

    def _on_reset(self) -> None:
        self.resets = 1

    def _reward(self) -> float:
        return float(self.ram.value)

    def _terminated(self) -> bool:
        return self.ram.value > 1


def test_default_state_is_neutral() -> None:
    state = _Idle()
    state.reset(_FakeRam())

    assert state.step(_FakeRam()) == (0.0, False, False, None)
    assert state.won() is False
    assert state.goal == "Wait"


def test_a_state_without_a_goal_fails_when_it_is_read() -> None:
    with pytest.raises(AttributeError):
        _Aimless().goal


def test_state_hooks_see_the_latest_ram() -> None:
    state = _Counting()
    state.reset(_FakeRam())

    assert state.resets == 1
    assert state.step(_FakeRam(value=2)) == (2.0, True, False, None)


class _Tracking(State[_FakeRam]):
    goal = "Track"

    def _on_reset(self) -> None:
        self.seen = 0

    def _see(self) -> None:
        self.seen += self.ram.value


def test_a_fresh_state_sees_its_first_ram_after_its_reset() -> None:
    state = _Tracking()
    state.reset(_FakeRam(value=1))

    assert state.seen == 1

from typing import Any, ClassVar, TypeVar

import numpy as np
from numpy.typing import NDArray

from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.search.ram import RamInfo
from retrospeedlab.search.states.state import State

Press = tuple[str, ...]


class CartridgeRam(RamInfo):
    def playing(self) -> bool:
        raise NotImplementedError

    def failed(self) -> bool:
        raise NotImplementedError

    def finished(self) -> bool:
        raise NotImplementedError


T = TypeVar("T", bound=CartridgeRam)


def action_table(actions: dict[str, Press]) -> NDArray[np.int8]:
    lengths = {len(press) for press in actions.values()}
    if len(lengths) != 1:
        raise ValueError(f"Every action must last the same number of frames, not {sorted(lengths)}")
    return np.array([[buttons_of(names) for names in press] for press in actions.values()], dtype=np.int8)


def held(names: str, frames: int) -> Press:
    return (names,) * frames


def tapped(tap: str, hold: str, frames: int) -> Press:
    return (f"{tap}+{hold}" if hold else tap,) + held(hold, frames - 1)


def repressed(press: str, hold: str, frames: int) -> Press:
    return (hold,) + held(f"{press}+{hold}" if hold else press, frames - 1)


class Menu(State[T]):
    goal = "Press START"
    first_stage: ClassVar[type[State[Any]]]

    def _next(self) -> type[State[Any]] | None:
        return self.first_stage if self.ram.playing() else None


class Stage(State[T]):
    goal: str
    number: ClassVar[int]
    following: ClassVar[type[State[Any]] | None]

    def _on_reset(self) -> None:
        self._progress = self.ram.progress()

    def _reward(self) -> float:
        progress = self.ram.progress()
        gained, self._progress = progress - self._progress, max(self._progress, progress)
        return float(max(0, gained))

    def _terminated(self) -> bool:
        return self.ram.failed()

    def _cleared(self) -> bool:
        return self.ram.level() == self.number + 1

    def _won(self) -> bool:
        return self.following is None and self.ram.finished()

    def _next(self) -> type[State[Any]] | None:
        return self.following if self.following is not None and self._cleared() else None

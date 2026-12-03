from collections.abc import Iterator
from pathlib import Path

from retrospeedlab.engine.route import NO_BUTTONS, Route, parse_route
from retrospeedlab.games.shared.pad import buttons_of

RUNS = Path(__file__).parent / "runs"


def load_route(path: Path) -> Route:
    return parse_route(path.read_text(encoding="utf-8"))


def format_route(route: Route) -> str:
    return "".join(f"{names or NO_BUTTONS} {frames}\n" for names, frames in route)


def route_frames(route: Route) -> Iterator[tuple[bool, ...]]:
    for names, frames in route:
        buttons = buttons_of(names)
        for _ in range(frames):
            yield buttons


def compressed(presses: list[str]) -> Route:
    steps: list[tuple[str, int]] = []
    for names in presses:
        if steps and steps[-1][0] == names:
            steps[-1] = (names, steps[-1][1] + 1)
        else:
            steps.append((names, 1))
    return tuple(steps)

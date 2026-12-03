Route = tuple[tuple[str, int], ...]
NO_BUTTONS = "-"


def parse_route(text: str) -> Route:
    steps: list[tuple[str, int]] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        names, frames = line.split()
        steps.append(("" if names == NO_BUTTONS else names, int(frames)))
    return tuple(steps)

import hashlib
from dataclasses import dataclass

from retrospeedlab.search.settings import SpeedrunSettings

KINDS = {
    "scout": "scouts",
    "backtracker": "backtrackers",
    "beam-scout": "beam_scouts",
    "vision-scout": "vision_scouts",
    "polisher": "polishers",
}
DRAW_BYTES = 8


@dataclass(frozen=True, slots=True)
class Allocation:
    arm: str
    workers: dict[str, int]


def static_workers(speedrun: SpeedrunSettings) -> dict[str, int]:
    return speedrun.model_dump(include=set(KINDS.values()))


def enabled(static: dict[str, int]) -> list[str]:
    return [kind for kind, count in static.items() if count > 0]


def measured(static: dict[str, int], shares: dict[str, float]) -> list[str]:
    return [kind for kind in enabled(static) if kind in shares]


def allocated(static: dict[str, int], shares: dict[str, float]) -> dict[str, int]:
    kinds = measured(static, shares)
    total = sum(static[kind] for kind in kinds)
    weight = sum(shares[kind] for kind in kinds)
    ideal = {kind: (total - len(kinds)) * shares[kind] / weight for kind in kinds}
    counts = {kind: 1 + int(ideal[kind]) for kind in kinds}
    remainders = sorted(kinds, key=lambda kind: ideal[kind] - int(ideal[kind]), reverse=True)
    for kind in remainders[: total - sum(counts.values())]:
        counts[kind] += 1
    return {kind: counts[kind] if kind in counts else static[kind] for kind in static}


def in_holdout(turn: int, slug: str, holdout: float) -> bool:
    digest = hashlib.sha256(f"{turn}/{slug}".encode()).digest()
    return int.from_bytes(digest[:DRAW_BYTES]) / 2 ** (8 * DRAW_BYTES) < holdout

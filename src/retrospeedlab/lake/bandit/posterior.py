from dataclasses import dataclass

import numpy as np
from experimentation_toolkit import ArmEvidence, thompson_allocation

PRIOR_WORKER_SECONDS = 3600.0


@dataclass(frozen=True, slots=True)
class Effort:
    role: str
    saved: int
    improvements: int
    worker_seconds: float


@dataclass(frozen=True, slots=True)
class Allocation:
    effort: Effort
    share: float
    best: float
    rate_mean: float
    rate_lower: float
    rate_upper: float


def evidence(effort: Effort) -> ArmEvidence:
    return ArmEvidence(arm=effort.role, reward=effort.saved, events=effort.improvements, exposure=effort.worker_seconds)


def allocations(efforts: list[Effort], min_share: float, draws: int, rng: np.random.Generator) -> list[Allocation]:
    allocated = thompson_allocation(
        [evidence(effort) for effort in efforts],
        minimum_share=min_share,
        prior_exposure=PRIOR_WORKER_SECONDS,
        draws=draws,
        rng=rng,
    )
    return [
        Allocation(effort, arm.share, arm.probability_best, arm.rate_mean, arm.rate_lower, arm.rate_upper)
        for effort, arm in zip(efforts, allocated, strict=True)
    ]

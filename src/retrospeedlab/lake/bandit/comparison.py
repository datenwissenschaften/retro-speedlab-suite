from dataclasses import dataclass

from experimentation_toolkit import (
    AnalysisResult,
    CorrectionMethod,
    Direction,
    MetricEvidence,
    analyze_continuous,
    judge_experiment,
)

from retrospeedlab.lake.experiments.analysis import ALPHA

METRIC = "frames_saved_per_hour"
BANDIT = "bandit"
HOLDOUT = "holdout"
MIN_TURNS = 12
SECONDS_PER_HOUR = 3600.0


@dataclass(frozen=True, slots=True)
class Turn:
    game: str
    turn: int
    arm: str
    saved: int
    seconds: float

    @property
    def saved_per_hour(self) -> float:
        return self.saved / (self.seconds / SECONDS_PER_HOUR)


@dataclass(frozen=True, slots=True)
class Comparison:
    holdout: int
    bandit: int
    result: AnalysisResult | None
    verdict: str


def per_hour(turns: list[Turn], arm: str) -> list[float]:
    return [turn.saved_per_hour for turn in turns if turn.arm == arm]


def compared(turns: list[Turn]) -> Comparison:
    holdout, bandit = per_hour(turns, HOLDOUT), per_hour(turns, BANDIT)
    enough = min(len(holdout), len(bandit)) >= MIN_TURNS
    result = analyze_continuous(control=holdout, treatment=bandit, metric_name=METRIC) if enough else None
    judged = judge_experiment(
        experiment=BANDIT,
        control=HOLDOUT,
        treatment=BANDIT,
        metrics=[MetricEvidence(name=METRIC, better=Direction.HIGHER, primary=True, result=result)],
        srm=None,
        correction=CorrectionMethod.HOLM,
        alpha=ALPHA,
    )
    return Comparison(len(holdout), len(bandit), result, judged.primary.verdict.value)

from dataclasses import dataclass

from experimentation_toolkit import Direction, SpendingFunction, detect_harm

from retrospeedlab.lake.experiments.analysis import ALPHA, FRAMES_SAVED
from retrospeedlab.lake.experiments.arms import MAX_HOURS, Arm

FIRST_LOOK = 2


@dataclass(frozen=True, slots=True)
class Harm:
    flagged: bool
    after_hours: int | None


def harm(before: Arm, after: Arm) -> Harm | None:
    if len(before.saved) < FIRST_LOOK or len(after.saved) < FIRST_LOOK:
        return None
    try:
        found = detect_harm(
            before=before.saved,
            after=after.saved,
            maximum_after=MAX_HOURS,
            better=Direction.HIGHER,
            alpha=ALPHA,
            spending=SpendingFunction.O_BRIEN_FLEMING,
            metric_name=FRAMES_SAVED,
        )
    except ValueError:
        return None
    return Harm(found.harmed, found.detected_after)

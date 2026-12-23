from datetime import datetime, timedelta

from pydantic import BaseModel, TypeAdapter

from ..chat_commands.lines import words
from ..live.speedrun import Speedrun

STALLED_AFTER = timedelta(hours=6)
SILENT_AFTER = timedelta(minutes=15)
PROGRESS_KINDS = ("found", "improved")
STALLED = "stalled"
HOUR = timedelta(hours=1)


class SearchEvent(BaseModel):
    at: datetime
    kind: str


EVENTS = TypeAdapter(list[SearchEvent])
PROGRESSED = TypeAdapter(datetime | None)


def last_progress(progressed: datetime | None, events: list[SearchEvent]) -> datetime | None:
    if progressed is not None:
        return progressed
    if not events:
        return None
    progress = [event.at for event in events if event.kind in PROGRESS_KINDS]
    return max(progress) if progress else min(event.at for event in events)


def stalled_alarm(run: Speedrun) -> str:
    where = (
        f"searching {words(run.searching)}"
        if run.stuck is None
        else f"stuck in {words(run.stuck.state)} after {run.stuck.searches} searches"
    )
    # Bugsink groups errors by their text, so the text names the threshold, not the span
    return f"The search has found nothing new for over {STALLED_AFTER // HOUR} hours; {where}."


def alarms(
    run: Speedrun,
    reported: datetime,
    published: datetime | None,
    events: list[SearchEvent],
    on_stream: datetime,
    now: datetime,
) -> dict[str, str]:
    # A silent runner is paused or off (Kamado is often switched off); the runner_silent alert reports it
    if now - reported > SILENT_AFTER:
        return {}
    # A won run that only stopped getting faster is no problem.
    if run.won:
        return {}
    progressed = last_progress(published, events)
    if progressed is None:
        return {}
    quiet = now - max(progressed, on_stream)
    if quiet <= STALLED_AFTER:
        return {}
    return {STALLED: stalled_alarm(run)}

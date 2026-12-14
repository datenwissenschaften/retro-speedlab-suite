from dataclasses import dataclass
from datetime import datetime, timedelta

from pydantic import BaseModel, TypeAdapter

from ..chat_commands.lines import words
from ..live.speedrun import Speedrun

STALLED_AFTER = timedelta(hours=6)
SILENT_AFTER = timedelta(minutes=15)
PROGRESS_KINDS = ("found", "improved")
STALLED = "stalled"
SILENT = "silent"
HOUR = timedelta(hours=1)
MINUTE = timedelta(minutes=1)


@dataclass(slots=True, frozen=True)
class Alarm:
    text: str
    facts: str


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


def stalled_alarm(run: Speedrun, quiet: timedelta) -> Alarm:
    hours = quiet // HOUR
    if run.stuck is None:
        where = f"searching {words(run.searching)}"
        state = f"It is searching {words(run.searching)}."
    else:
        where = f"stuck in {words(run.stuck.state)} after {run.stuck.searches} searches"
        state = f"It is stuck in {words(run.stuck.state)} and has searched that spot {run.stuck.searches} times."
    known = f"The speedrun search of {run.game.title} has found no new or faster route for {hours} hours.\n{state}"
    # Bugsink groups errors by their text, so the text names the threshold, not the span
    return Alarm(f"The search has found nothing new for over {STALLED_AFTER // HOUR} hours; {where}.", known)


def silent_alarm(quiet: timedelta) -> Alarm:
    minutes = quiet // MINUTE
    known = f"The speedrun search has sent no live update for {minutes} minutes, so it has probably stopped."
    return Alarm(f"The search has not reported for over {SILENT_AFTER // MINUTE} minutes; it looks down.", known)


def silence_alarms(silence: timedelta) -> dict[str, Alarm]:
    return {SILENT: silent_alarm(silence)} if silence > SILENT_AFTER else {}


def alarms(
    run: Speedrun,
    reported: datetime,
    published: datetime | None,
    events: list[SearchEvent],
    on_stream: datetime,
    now: datetime,
) -> dict[str, Alarm]:
    silent = silence_alarms(now - reported)
    if silent:
        return silent
    # A won run that only stopped getting faster is no problem.
    if run.won:
        return {}
    progressed = last_progress(published, events)
    if progressed is None:
        return {}
    quiet = now - max(progressed, on_stream)
    if quiet <= STALLED_AFTER:
        return {}
    return {STALLED: stalled_alarm(run, quiet)}

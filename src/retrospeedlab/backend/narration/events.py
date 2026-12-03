from .moment import Moment, focus

START = "start"
WON = "won"
LAB_FINISHED = "lab_finished"
LAB_STARTED = "lab_started"
STUCK = "stuck"
LEVEL = "level"
SEGMENT = "segment"
FASTER = "faster"
MOVED = "moved"
UPDATE = "update"
QUESTION = "question"

DESCRIPTIONS = {
    START: "The stream just started watching the run",
    WON: "The AI just beat the whole game in a verified run",
    LAB_FINISHED: "Claude's lab run just finished",
    LAB_STARTED: "Claude just jumped into the lab to code a fix for the AI",
    STUCK: "The search just got stuck",
    LEVEL: "The AI just finished a level",
    SEGMENT: "The AI just got further into the game than before",
    FASTER: "The AI just found a faster route to the same point",
    MOVED: "The search just moved on to another level",
    UPDATE: "Nothing new happened in the last minute; the search keeps going",
    QUESTION: "A viewer asked the AI a question about the run",
}


def _stuck_changed(previous: Moment, current: Moment) -> bool:
    if current.stuck is None:
        return False
    return previous.stuck is None or previous.stuck.state != current.stuck.state


def _same_part(previous: Moment, current: Moment) -> bool:
    return previous.movie is not None and current.movie is not None and previous.movie.part == current.movie.part


def _further(previous: Moment, current: Moment) -> bool:
    if current.won or current.movie is None:
        return False
    if not _same_part(previous, current):
        return True
    return len(current.movie.segments) > len(previous.movie.segments)


def _faster(previous: Moment, current: Moment) -> bool:
    if not _same_part(previous, current):
        return False
    same_point = len(current.movie.segments) == len(previous.movie.segments)
    return same_point and current.movie.seconds < previous.movie.seconds


def event_kind(previous: Moment | None, current: Moment) -> str | None:
    if previous is None:
        return START
    happened = (
        (WON, current.won and not previous.won),
        (LAB_FINISHED, previous.lab_active and not current.lab_active),
        (LAB_STARTED, current.lab_active and not previous.lab_active),
        (STUCK, _stuck_changed(previous, current)),
        (LEVEL, current.finished_levels > previous.finished_levels),
        (SEGMENT, _further(previous, current)),
        (FASTER, _faster(previous, current)),
        (MOVED, focus(previous) != focus(current)),
    )
    return next((kind for kind, change in happened if change), None)

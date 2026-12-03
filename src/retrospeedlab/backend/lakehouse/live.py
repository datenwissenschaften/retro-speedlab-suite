from datetime import datetime, timedelta

from pydantic import BaseModel

from ..database import utc_now
from .lake import CHAT_PULSE, LAB_STATUS, POLICY_PULSE, SEARCH_PULSE, Row, rows

COUNTED_FRESH = timedelta(minutes=15)
WINDOW = timedelta(hours=1)
CHAT_FRESH = timedelta(minutes=15)
LAB_FRESH = timedelta(minutes=90)


class SearchPulse(BaseModel):
    game: str
    attempts_last_hour: int
    attempts_per_minute: float
    crossings_last_hour: int
    frames_saved_last_hour: int
    improvements_last_hour: int
    records_last_hour: int
    last_event_at: datetime
    updated_at: datetime


class PolicyPulse(BaseModel):
    game: str
    run: str | None
    round: int
    reward: float
    loss: float | None
    entropy: float | None
    exit_rate: float | None
    rounds_last_hour: int
    reward_mean_last_hour: float
    last_event_at: datetime
    updated_at: datetime


class LabStatus(BaseModel):
    game: str
    stamp: str
    kind: str
    outcome: str | None
    commits: int | None
    last_event_at: datetime


class ChatPulse(BaseModel):
    channel: str
    messages_last_minute: int
    chatters_last_minute: int
    messages_last_hour: int
    most_chatters_in_a_minute: int
    last_event_at: datetime
    updated_at: datetime


class LivePulse(BaseModel):
    search: list[SearchPulse]
    policy: list[PolicyPulse]
    lab: LabStatus | None
    chat: ChatPulse | None


def fresh(found: list[Row], age: timedelta) -> list[Row]:
    oldest = utc_now() - age
    return [row for row in found if row["last_event_at"] >= oldest]


def counted(found: list[Row], age: timedelta) -> list[Row]:
    oldest = utc_now() - COUNTED_FRESH
    return [row for row in fresh(found, age) if row["updated_at"] >= oldest]


def first[T: BaseModel](kind: type[T], found: list[Row]) -> T | None:
    return None if not found else kind.model_validate(found[0])


def policy_pulses() -> list[PolicyPulse]:
    return [PolicyPulse.model_validate(row) for row in counted(rows(POLICY_PULSE), WINDOW)]


def game_policy(game: str | None) -> PolicyPulse | None:
    return next((pulse for pulse in policy_pulses() if pulse.game == game), None)


def live_pulse() -> LivePulse:
    return LivePulse(
        search=[SearchPulse.model_validate(row) for row in counted(rows(SEARCH_PULSE), WINDOW)],
        policy=policy_pulses(),
        lab=first(LabStatus, fresh(rows(LAB_STATUS), LAB_FRESH)),
        chat=first(ChatPulse, counted(rows(CHAT_PULSE), CHAT_FRESH)),
    )

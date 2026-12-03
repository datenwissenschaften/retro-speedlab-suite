from dataclasses import dataclass
from typing import Literal

Way = Literal["up", "down"]

TWITCH_VIEWERS = "twitch_viewers"
TWITCH_FOLLOWERS = "twitch_followers"
CHAT_MESSAGES = "chat_messages"
GAMES_PLAYS = "games_plays"
ITCH_PLAYS = "itch_plays"
VISITORS = "visitors"
CTA_CLICK_RATE = "cta_click_rate"
RECORDS = "records"
LAB_DEPLOYED = "lab_deployed"
LAB_SPEND = "lab_spend"
ERRORS = "errors"
DOWNTIME = "downtime"


@dataclass(frozen=True, slots=True)
class DailyMetric:
    key: str
    label: str
    unit: str
    good_when: Way


# the owner's morning numbers: the lake builds one value per metric and UTC day, the backend compares the days
GROUPS: dict[str, tuple[DailyMetric, ...]] = {
    "Audience": (
        DailyMetric(TWITCH_VIEWERS, "Twitch average viewers while live", "", "up"),
        DailyMetric(TWITCH_FOLLOWERS, "New Twitch followers", "", "up"),
        DailyMetric(CHAT_MESSAGES, "Twitch chat messages", "", "up"),
    ),
    "Play": (
        DailyMetric(GAMES_PLAYS, "Games started on games.retrospeedlab.com", "", "up"),
        DailyMetric(ITCH_PLAYS, "Games started on itch.io", "", "up"),
    ),
    "Website": (
        DailyMetric(VISITORS, "Website visitors", "", "up"),
        DailyMetric(CTA_CLICK_RATE, "Call-to-action click rate", "%", "up"),
    ),
    "The AI": (
        DailyMetric(RECORDS, "Records broken", "", "up"),
        DailyMetric(LAB_DEPLOYED, "Lab runs deployed", "", "up"),
        DailyMetric(LAB_SPEND, "Lab spend", "USD", "down"),
    ),
    "Health": (
        DailyMetric(ERRORS, "Error events in Bugsink", "", "down"),
        DailyMetric(DOWNTIME, "Downtime of the worst monitor", "min", "down"),
    ),
}
METRICS = frozenset(metric.key for metrics in GROUPS.values() for metric in metrics)

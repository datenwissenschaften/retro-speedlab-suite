from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, NonNegativeFloat, NonNegativeInt

KEPT = timedelta(hours=1)
MINUTE = timedelta(minutes=1)
FULL_CONTROL_LEVEL = 5
BLOCKED = "blocked"
OBS_ACTIONS = {
    BLOCKED: "the overlay cannot control the stream, its browser source needs Full access to OBS",
    "watching": "the overlay keeps the stream alive and restarts it every day at 00:00 UTC",
    "stopped": "the overlay stopped the stream for the daily restart at 00:00 UTC",
    "started": "the overlay started the stream",
    "reconnecting": "the overlay stopped the stream to reconnect it, Twitch has not shown it live while OBS sends",
}
Label = Annotated[str, Field(min_length=1, max_length=200)]


class Strict(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class VideoState(Strict):
    ready_state: Annotated[int, Field(ge=0, le=4)]
    paused: bool
    dropped_frames: NonNegativeInt
    total_frames: NonNegativeInt
    stalled: NonNegativeInt
    waiting: NonNegativeInt
    errors: NonNegativeInt


class Heartbeat(Strict):
    page: Label
    build: Label | None
    on_air: bool
    scene: Label
    uptime_seconds: NonNegativeFloat
    frame_age_seconds: NonNegativeFloat
    data_age_seconds: NonNegativeFloat
    reloads: NonNegativeInt
    reloaded_at: datetime | None
    reload_reason: Literal["picture", "data"] | None
    heap_mb: NonNegativeFloat | None
    video: VideoState

    def line(self) -> str:
        video = self.video
        return (
            f"Overlay {self.page[:8]} {self.scene} on air {self.on_air}: picture {self.frame_age_seconds:.0f} s, "
            f"data {self.data_age_seconds:.0f} s, up {self.uptime_seconds:.0f} s, {self.reloads} reloads, "
            f"video ready {video.ready_state} paused {video.paused} dropped {video.dropped_frames}/"
            f"{video.total_frames} stalled {video.stalled} waiting {video.waiting} errors {video.errors}, "
            f"heap {self.heap_mb} MB, build {self.build}"
        )


class ObsReport(Strict):
    level: Annotated[int, Field(ge=0, le=FULL_CONTROL_LEVEL)]
    action: Literal["blocked", "watching", "stopped", "started", "reconnecting"]

    def line(self) -> str:
        return f"OBS: {OBS_ACTIONS[self.action]} (level {self.level})"


@dataclass(frozen=True, slots=True)
class Received:
    at: datetime
    beat: Heartbeat


class TwitchState(Strict):
    offline_minutes: NonNegativeFloat | None


class OverlayBoard:
    def __init__(self) -> None:
        self.pages: dict[str, Received] = {}
        self.twitch_live_at: datetime | None = None

    def receive(self, beat: Heartbeat, now: datetime) -> None:
        kept = {page: received for page, received in self.pages.items() if now - received.at < KEPT}
        self.pages = {**kept, beat.page: Received(now, beat)}

    def received(self) -> list[Received]:
        return list(self.pages.values())

    def twitch(self, now: datetime) -> TwitchState:
        if self.twitch_live_at is None:
            return TwitchState(offline_minutes=None)
        return TwitchState(offline_minutes=(now - self.twitch_live_at) / MINUTE)

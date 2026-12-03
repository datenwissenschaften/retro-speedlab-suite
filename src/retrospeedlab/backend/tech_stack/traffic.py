import statistics
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime

from .model import BackendAnalytics

DURATIONS_KEPT = 1000
MILLISECONDS_PER_SECOND = 1000
UPLOAD = "PUT"
SNAPSHOT_PATH = "/live/snapshot"
MOVIE_PART_PATH = "/movie.mp4/parts/"


@dataclass(slots=True)
class Traffic:
    started_at: datetime
    requests: int
    live_updates: int
    movie_parts: int
    durations: deque[float]

    def record(self, method: str, path: str, seconds: float) -> None:
        self.requests += 1
        self.durations.append(seconds)
        if method != UPLOAD:
            return
        self.live_updates += path.endswith(SNAPSHOT_PATH)
        self.movie_parts += MOVIE_PART_PATH in path

    def analytics(self) -> BackendAnalytics:
        median = statistics.median(self.durations) * MILLISECONDS_PER_SECOND if self.durations else None
        return BackendAnalytics(
            up_since=self.started_at,
            requests=self.requests,
            median_response_ms=median,
            live_updates=self.live_updates,
            movie_parts=self.movie_parts,
        )


def started_traffic() -> Traffic:
    return Traffic(datetime.now(UTC), 0, 0, 0, deque(maxlen=DURATIONS_KEPT))


traffic = started_traffic()

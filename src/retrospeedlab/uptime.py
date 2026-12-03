from dataclasses import dataclass
from typing import Any

DOWN = 0
PERCENT = 100
DAY_SUFFIX = "_24"
NAME_SEPARATOR = " - "


@dataclass(slots=True, frozen=True)
class StatusMonitor:
    key: str
    name: str
    up: bool
    uptime_percent: float
    ping: float


def monitor_name(name: str) -> str:
    return name.split(NAME_SEPARATOR)[-1]


def status_paths(page: str) -> tuple[str, str]:
    return f"/api/status-page/{page}", f"/api/status-page/heartbeat/{page}"


def status_monitors(listing: dict[str, Any], beats: dict[str, Any]) -> list[StatusMonitor]:
    found = [monitor for group in listing["publicGroupList"] for monitor in group["monitorList"]]
    monitors: list[StatusMonitor] = []
    for monitor in found:
        key = str(monitor["id"])
        heartbeats = beats["heartbeatList"][key]
        if not heartbeats:
            continue
        uptime = beats["uptimeList"][f"{key}{DAY_SUFFIX}"] * PERCENT
        last = heartbeats[-1]
        monitors.append(StatusMonitor(key, monitor_name(monitor["name"]), last["status"] != DOWN, uptime, last["ping"]))
    return monitors

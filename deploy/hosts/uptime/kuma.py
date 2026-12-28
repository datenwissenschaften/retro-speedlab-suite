import subprocess
import time
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlsplit

import httpx
import yaml
from loguru import logger
from uptime_kuma_api import MonitorType, UptimeKumaApi

API_URL = "https://api.retrospeedlab.com"
HOST = "kura"
KEY_FILE = Path("/etc/apps-report/upload-key")
MONITORS_FILE = Path(__file__).with_name("monitors.yaml")
CONTAINER = "uptime.web.1"
ADDRESS = "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}"
KUMA_PORT = 3001
TIMEOUT_SECONDS = 30.0
POLL_SECONDS = 0.5
DAY_HOURS = 24
MONTH_HOURS = 720
PERCENT = 100
RETRIES = 2
ACCEPTED = ["200-299"]
STATUSES = {0: "down", 1: "up", 2: "pending", 3: "maintenance"}


# uptime-kuma-api 1.2.1 predates the conditions that Kuma 2 requires of every new monitor
class Kuma(UptimeKumaApi):
    def _call(self, event: str, data: Any = None) -> Any:
        return cast(Any, super())._call(event, data | {"conditions": []} if event == "add" else data)


def load(path: Path) -> dict[str, int]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["monitors"]


def retired(path: Path) -> list[str]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["retired"]


def domain(url: str | None) -> str | None:
    return None if url is None else urlsplit(url).hostname


# uptime-kuma-api 1.2.1 appends a heartbeat list that Kuma sends again as one nested item
def flat(beats: list[Any]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for item in beats:
        found.extend(cast(list[dict[str, Any]], item) if isinstance(item, list) else [item])
    return found


def status(monitor: dict[str, Any], beats: list[Any]) -> str:
    if not monitor["active"]:
        return "paused"
    found = flat(beats)
    # a monitor without a beat yet has not finished its first check
    return STATUSES[found[-1]["status"]] if found else "pending"


def report(
    monitors: list[dict[str, Any]], heartbeats: dict[int, list[Any]], uptime: dict[int, dict[int, float]]
) -> list[dict[str, Any]]:
    return [
        {
            "name": monitor["name"],
            "domain": domain(monitor["url"]),
            "status": status(monitor, heartbeats[monitor["id"]]),
            "day_percent": uptime[monitor["id"]][DAY_HOURS] * PERCENT,
            "month_percent": uptime[monitor["id"]][MONTH_HOURS] * PERCENT,
        }
        for monitor in monitors
    ]


def missing(wanted: dict[str, int], monitors: list[dict[str, Any]]) -> dict[str, int]:
    watched = {monitor["url"] for monitor in monitors}
    return {url: interval for url, interval in wanted.items() if url not in watched}


# the reader only ever adds monitors, so a URL dropped from the list keeps its monitor until it is retired
def stale(gone: list[str], monitors: list[dict[str, Any]]) -> list[int]:
    return [monitor["id"] for monitor in monitors if monitor["url"] in gone]


def kuma_url() -> str:
    command = ["docker", "inspect", "--format", ADDRESS, CONTAINER]
    found = subprocess.run(command, capture_output=True, text=True, check=True, timeout=TIMEOUT_SECONDS)
    return f"http://{found.stdout.strip()}:{KUMA_PORT}"


# After the login Kuma sends every monitor's heartbeats first, then each one's uptime over a day and a month.
def measured(api: Kuma, keys: list[int]) -> dict[int, dict[int, float]]:
    deadline = time.monotonic() + TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        uptime = cast(dict[int, dict[int, float]], api.uptime())
        if all(key in uptime and {DAY_HOURS, MONTH_HOURS} <= uptime[key].keys() for key in keys):
            return uptime
        time.sleep(POLL_SECONDS)
    raise TimeoutError(f"Uptime Kuma did not send the uptime of every monitor within {TIMEOUT_SECONDS} seconds")


def add(api: Kuma, wanted: dict[str, int], notifications: list[int]) -> None:
    for url, interval in wanted.items():
        name = domain(url)
        api.add_monitor(
            type=MonitorType.HTTP,
            name=name,
            url=url,
            interval=interval,
            retryInterval=interval,
            maxretries=RETRIES,
            accepted_statuscodes=ACCEPTED,
            notificationIDList=notifications,
        )
        logger.info(f"Uptime Kuma watches {name} every {interval} seconds")


def main() -> None:
    wanted, gone, key = load(MONITORS_FILE), retired(MONITORS_FILE), KEY_FILE.read_text(encoding="utf-8").strip()
    api = Kuma(kuma_url(), timeout=TIMEOUT_SECONDS)
    try:
        monitors = cast(list[dict[str, Any]], api.get_monitors())
        for monitor_id in stale(gone, monitors):
            api.delete_monitor(monitor_id)
            logger.info(f"Uptime Kuma no longer watches the retired monitor #{monitor_id}")
        monitors = [monitor for monitor in monitors if monitor["url"] not in gone]
        uptime = measured(api, [monitor["id"] for monitor in monitors])
        heartbeats = cast(dict[int, list[Any]], api.get_heartbeats())
        found = report(monitors, heartbeats, uptime)
        listed = cast(list[dict[str, Any]], api.get_notifications())
        notifications: list[int] = [notification["id"] for notification in listed if notification["isDefault"]]
        if not notifications:
            raise RuntimeError("Uptime Kuma has no default notification for the new monitors")
        add(api, missing(wanted, monitors), notifications)
    finally:
        api.disconnect()
    headers = {"X-API-Key": key}
    url = f"{API_URL}/hosts/{HOST}/uptime"
    httpx.put(url, json={"monitors": found}, headers=headers, timeout=TIMEOUT_SECONDS).raise_for_status()


if __name__ == "__main__":
    main()

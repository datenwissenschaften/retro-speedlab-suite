import subprocess
import time
from dataclasses import dataclass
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
# the list comes from main, so a merged change reaches Kuma within one run
LIST_URL = (
    "https://raw.githubusercontent.com/datenwissenschaften/retro-speedlab-suite/main/deploy/hosts/uptime/monitors.yaml"
)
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


@dataclass(slots=True)
class Listing:
    monitors: dict[str, int]
    keywords: dict[str, str]
    retired: list[str]


def listing(text: str) -> Listing:
    found = yaml.safe_load(text)
    return Listing(monitors=found["monitors"], keywords=found["keywords"], retired=found["retired"])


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


def rekeyed(keywords: dict[str, str], monitors: list[dict[str, Any]]) -> dict[int, str]:
    checks = [monitor for monitor in monitors if monitor["type"] == MonitorType.KEYWORD]
    changed: dict[int, str] = {}
    for url, keyword in keywords.items():
        watching = [check for check in checks if check["url"] == url]
        if not watching:
            raise ValueError(f"no keyword check watches {url}")
        changed |= {check["id"]: keyword for check in watching if check["keyword"] != keyword}
    return changed


def kuma_url() -> str:
    command = ["docker", "inspect", "--format", ADDRESS, CONTAINER]
    found = subprocess.run(command, capture_output=True, text=True, check=True, timeout=TIMEOUT_SECONDS)
    return f"http://{found.stdout.strip()}:{KUMA_PORT}"


# After the login Kuma sends every monitor's heartbeats and its uptime over a day and a month, in no fixed order.
def measured(api: Kuma, keys: list[int]) -> tuple[dict[int, list[Any]], dict[int, dict[int, float]]]:
    deadline = time.monotonic() + TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        heartbeats = cast(dict[int, list[Any]], api.get_heartbeats())
        uptime = cast(dict[int, dict[int, float]], api.uptime())
        if all(key in heartbeats and key in uptime and {DAY_HOURS, MONTH_HOURS} <= uptime[key].keys() for key in keys):
            return heartbeats, uptime
        time.sleep(POLL_SECONDS)
    raise TimeoutError(f"Uptime Kuma did not send every monitor's beats and uptime within {TIMEOUT_SECONDS} seconds")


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
    listed = listing(httpx.get(LIST_URL, timeout=TIMEOUT_SECONDS).raise_for_status().text)
    key = KEY_FILE.read_text(encoding="utf-8").strip()
    api = Kuma(kuma_url(), timeout=TIMEOUT_SECONDS)
    try:
        monitors = cast(list[dict[str, Any]], api.get_monitors())
        for monitor_id in stale(listed.retired, monitors):
            api.delete_monitor(monitor_id)
            logger.info(f"Uptime Kuma no longer watches the retired monitor #{monitor_id}")
        monitors = [monitor for monitor in monitors if monitor["url"] not in listed.retired]
        for monitor_id, keyword in rekeyed(listed.keywords, monitors).items():
            api.edit_monitor(monitor_id, keyword=keyword)
            logger.info(f"Uptime Kuma's monitor #{monitor_id} now looks for {keyword}")
        heartbeats, uptime = measured(api, [monitor["id"] for monitor in monitors])
        found = report(monitors, heartbeats, uptime)
        sent = cast(list[dict[str, Any]], api.get_notifications())
        notifications: list[int] = [notification["id"] for notification in sent if notification["isDefault"]]
        if not notifications:
            raise RuntimeError("Uptime Kuma has no default notification for the new monitors")
        add(api, missing(listed.monitors, monitors), notifications)
    finally:
        api.disconnect()
    headers = {"X-API-Key": key}
    url = f"{API_URL}/hosts/{HOST}/uptime"
    httpx.put(url, json={"monitors": found}, headers=headers, timeout=TIMEOUT_SECONDS).raise_for_status()


if __name__ == "__main__":
    main()

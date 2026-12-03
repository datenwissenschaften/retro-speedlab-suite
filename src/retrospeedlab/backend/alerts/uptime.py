import httpx
from loguru import logger

from retrospeedlab.uptime import status_monitors, status_paths

from .readings import Monitor
from .rules import UptimePage

TIMEOUT_SECONDS = 15.0


def fetch_monitors(page: UptimePage) -> list[Monitor] | None:
    listing_path, beats_path = status_paths(page.page)
    try:
        with httpx.Client(base_url=page.url, timeout=TIMEOUT_SECONDS) as client:
            listing = client.get(listing_path).raise_for_status().json()
            beats = client.get(beats_path).raise_for_status().json()
    except httpx.HTTPError as error:
        logger.warning(f"Alerts: Uptime Kuma's status page cannot be read: {error!r}")
        return None
    return [Monitor(found.name, found.up, found.uptime_percent) for found in status_monitors(listing, beats)]

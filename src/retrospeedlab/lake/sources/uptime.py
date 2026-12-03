from retrospeedlab.lake.sources.http import client, get_json
from retrospeedlab.lake.sources.number import Number
from retrospeedlab.lake.sources.settings import UptimeSettings
from retrospeedlab.uptime import status_monitors, status_paths

UPTIME_PAGE = "retrospeedlab"


def uptime_numbers(settings: UptimeSettings) -> list[Number]:
    listing_path, beats_path = status_paths(UPTIME_PAGE)
    with client(settings.url, {}) as session:
        listing = get_json(session, listing_path, {})
        beats = get_json(session, beats_path, {})
    numbers: list[Number] = []
    for found in status_monitors(listing, beats):
        numbers.append(
            Number(f"uptime/{found.key}", f"{found.name} uptime", round(found.uptime_percent, 2), "%", "last 24 hours")
        )
        numbers.append(Number(f"ping/{found.key}", f"{found.name} response", found.ping, "ms", "last check"))
    return numbers

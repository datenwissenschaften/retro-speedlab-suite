from retrospeedlab.uptime import StatusMonitor, status_monitors, status_paths

LISTING = {"publicGroupList": [{"monitorList": [{"id": 9, "name": "Main - Website"}, {"id": 11, "name": "Paused"}]}]}
BEATS = {
    "heartbeatList": {"9": [{"status": 1, "ping": 40.0}, {"status": 0, "ping": 80.0}], "11": []},
    "uptimeList": {"9_24": 0.9986, "11_24": 0},
}


def test_a_status_page_lists_the_monitors_with_heartbeats_by_their_short_name() -> None:
    assert status_monitors(LISTING, BEATS) == [StatusMonitor("9", "Website", False, 99.86, 80.0)]


def test_a_status_page_is_read_from_its_listing_and_its_heartbeats() -> None:
    assert status_paths("retrospeedlab") == (
        "/api/status-page/retrospeedlab",
        "/api/status-page/heartbeat/retrospeedlab",
    )

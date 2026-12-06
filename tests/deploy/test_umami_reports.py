import json
from datetime import UTC, datetime

import httpx

from deploy.umami.reports import sync

WEBSITE = "website"
NOW = datetime(2026, 12, 6, 12, tzinfo=UTC)


def saved_by(reports: list[dict[str, str]]) -> list[tuple[str, str, dict[str, object]]]:
    posted: list[tuple[str, str, dict[str, object]]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            assert request.url.params["websiteId"] == WEBSITE
            return httpx.Response(200, json={"data": reports})
        posted.append((request.method, request.url.path, json.loads(request.content)))
        return httpx.Response(200, json={})

    with httpx.Client(base_url="https://umami.test/api", transport=httpx.MockTransport(answer)) as session:
        sync(session, WEBSITE, NOW)
    return posted


def test_the_reports_are_created_for_the_website_over_the_last_week() -> None:
    posted = saved_by([])

    assert [(method, path) for method, path, _ in posted] == [("POST", "/api/reports"), ("POST", "/api/reports")]
    utm, referrers = (report for _, _, report in posted)
    assert (utm["type"], utm["websiteId"]) == ("utm", WEBSITE)
    assert referrers["type"] == "insights"
    assert referrers["parameters"] == {
        "fields": [{"name": "referrer", "type": "string", "label": "Referrer"}],
        "filters": [],
        "dateRange": {
            "value": "7day",
            "startDate": "2026-11-29T12:00:00+00:00",
            "endDate": "2026-12-06T12:00:00+00:00",
        },
    }


def test_a_second_run_updates_the_saved_reports_instead_of_adding_copies() -> None:
    posted = saved_by([{"id": "a", "name": "Visits per UTM tag"}, {"id": "b", "name": "Referrers"}])

    assert [path for _, path, _ in posted] == ["/api/reports/a", "/api/reports/b"]

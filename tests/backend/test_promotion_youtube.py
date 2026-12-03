import httpx
import respx

from retrospeedlab.backend.promotion.networks.youtube import REPORTS_URL, TOKEN_URL, performance

SETTINGS = {"client_id": "client", "client_secret": "secret", "refresh_token": "refresh"}


@respx.mock
def test_a_shorts_performance_comes_from_the_analytics_api_with_a_refreshed_token() -> None:
    token = respx.post(TOKEN_URL).respond(json={"access_token": "fresh"})
    report = respx.get(REPORTS_URL).respond(json={"rows": [[1200, 31.5, 40, 3]]})

    found = performance(SETTINGS, "abc123")

    assert (found.views, found.average_view_seconds, found.likes, found.subscribers_gained) == (1200, 31.5, 40, 3)
    assert "refresh_token=refresh" in token.calls[0].request.content.decode()
    assert report.calls[0].request.headers["authorization"] == "Bearer fresh"
    assert report.calls[0].request.url.params["filters"] == "video==abc123"


@respx.mock
def test_a_short_without_rows_has_no_views_yet() -> None:
    respx.post(TOKEN_URL).respond(json={"access_token": "fresh"})
    respx.get(REPORTS_URL).mock(return_value=httpx.Response(200, json={"columnHeaders": []}))

    assert performance(SETTINGS, "abc123").views == 0

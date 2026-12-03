from retrospeedlab.backend.tech_stack.traffic import started_traffic

MILLISECONDS = 1000


def test_the_backend_counts_what_it_serves_and_relays() -> None:
    traffic = started_traffic()

    traffic.record("GET", "/api/live/speedrun", 0.010)
    traffic.record("PUT", "/api/live/snapshot", 0.020)
    traffic.record("PUT", "/api/games/comet_courier/movie.mp4/parts/3", 0.030)
    analytics = traffic.analytics()

    assert (analytics.requests, analytics.live_updates, analytics.movie_parts) == (3, 1, 1)
    assert round(analytics.median_response_ms) == 0.020 * MILLISECONDS


def test_a_fresh_backend_has_no_response_time_yet() -> None:
    assert started_traffic().analytics().median_response_ms is None

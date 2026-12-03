import json

import httpx

from retrospeedlab.runner.crash_loop import CRASH_LOOP_PATH, report_crash_loop


def test_a_crash_loop_reaches_the_backend_alert_board() -> None:
    sent: list[httpx.Request] = []

    def backend(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return httpx.Response(204)

    with httpx.Client(base_url="https://backend.test", transport=httpx.MockTransport(backend)) as client:
        report_crash_loop(client, "key", 3, "duskstep", 1)

    assert sent[0].url.path == CRASH_LOOP_PATH
    assert sent[0].headers["x-api-key"] == "key"
    assert json.loads(sent[0].content) == {"game": "duskstep", "stops": 4, "exit_code": 1}

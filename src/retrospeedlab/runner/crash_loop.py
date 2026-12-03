import httpx
from loguru import logger

from retrospeedlab.runner.schedule import API_KEY_HEADER

CRASH_LOOP_PATH = "/alerts/search-crash-loop"


def report_crash_loop(client: httpx.Client, api_key: str, restarts: int, slug: str, exit_code: int) -> None:
    stops = restarts + 1
    logger.error(
        f"Search crash loop: the {slug} search stopped {stops} times this turn, last with exit code {exit_code},"
        " and waits for its next turn"
    )
    try:
        response = client.post(
            CRASH_LOOP_PATH,
            json={"game": slug, "stops": stops, "exit_code": exit_code},
            headers={API_KEY_HEADER: api_key},
        )
        response.raise_for_status()
    except httpx.HTTPError as error:
        logger.error(f"The backend did not take the {slug} search crash loop: {error}")

from dataclasses import asdict, dataclass

import httpx
from loguru import logger

SCHEDULE_PATH = "/rotation"
API_KEY_HEADER = "x-api-key"


@dataclass(slots=True, frozen=True)
class ScheduledTurn:
    starts_at: str
    ends_at: str
    best_runs: bool
    games: list[str]


def publish_schedule(client: httpx.Client, api_key: str, turns: list[ScheduledTurn]) -> None:
    try:
        response = client.put(
            SCHEDULE_PATH, json={"turns": [asdict(turn) for turn in turns]}, headers={API_KEY_HEADER: api_key}
        )
        response.raise_for_status()
    except httpx.HTTPError as error:
        logger.warning(f"The backend did not take the stream schedule: {error}")
        return
    logger.info(f"Published the schedule of the next {len(turns)} turns")

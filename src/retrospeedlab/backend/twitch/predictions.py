import httpx

from ..oauth.session import OAuthSession
from .helix import REQUEST_TIMEOUT_SECONDS, send

VALIDATE_URL = "https://id.twitch.tv/oauth2/validate"
PREDICTIONS_PATH = "/predictions"
PREDICTION_SCOPE = "channel:manage:predictions"
VOTING_SECONDS = 300
YES = "Yes"
NO = "No"
RESOLVED = "RESOLVED"


async def granted_scopes(session: OAuthSession) -> list[str]:
    headers = {"Authorization": f"OAuth {await session.token()}"}
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.get(VALIDATE_URL, headers=headers)
        response.raise_for_status()
    return response.json()["scopes"]


async def open_prediction(client: httpx.AsyncClient, broadcaster: str, title: str) -> dict:
    body = {
        "broadcaster_id": broadcaster,
        "title": title,
        "outcomes": [{"title": YES}, {"title": NO}],
        "prediction_window": VOTING_SECONDS,
    }
    return (await send(client, "POST", PREDICTIONS_PATH, {}, body)).json()["data"][0]


async def resolve_prediction(client: httpx.AsyncClient, broadcaster: str, prediction: str, winner: str) -> None:
    body = {"broadcaster_id": broadcaster, "id": prediction, "status": RESOLVED, "winning_outcome_id": winner}
    await send(client, "PATCH", PREDICTIONS_PATH, {}, body)

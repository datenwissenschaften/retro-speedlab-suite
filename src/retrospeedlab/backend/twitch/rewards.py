from dataclasses import asdict, dataclass

import httpx

from .helix import send

REWARDS_PATH = "/channel_points/custom_rewards"
REDEMPTIONS_PATH = "/channel_points/custom_rewards/redemptions"
SUBSCRIPTIONS_PATH = "/eventsub/subscriptions"
REDEMPTION_EVENT = "channel.channel_points_custom_reward_redemption.add"
FULFILLED = "FULFILLED"
CANCELED = "CANCELED"
UNFULFILLED = "UNFULFILLED"
BACKLOG_PAGE = 50


@dataclass(slots=True, frozen=True)
class Reward:
    title: str
    cost: int
    prompt: str
    is_user_input_required: bool
    is_global_cooldown_enabled: bool
    global_cooldown_seconds: int


ASK_REWARD = Reward(
    title="Ask the AI",
    cost=500,
    prompt="Ask the AI about its speedrun. It answers in chat from the live run's data.",
    is_user_input_required=True,
    is_global_cooldown_enabled=False,
    global_cooldown_seconds=0,
)


async def reward_id(client: httpx.AsyncClient, broadcaster: str, reward: Reward) -> str:
    params = {"broadcaster_id": broadcaster, "only_manageable_rewards": "true"}
    rewards = (await send(client, "GET", REWARDS_PATH, params, None)).json()["data"]
    found = [listed for listed in rewards if listed["title"] == reward.title]
    if not found:
        created = await send(client, "POST", REWARDS_PATH, {"broadcaster_id": broadcaster}, asdict(reward))
        return created.json()["data"][0]["id"]
    if not same_cooldown(found[0]["global_cooldown_setting"], reward):
        await update_reward(client, broadcaster, found[0]["id"], cooldown(reward))
    return found[0]["id"]


def same_cooldown(setting: dict, reward: Reward) -> bool:
    if setting["is_enabled"] != reward.is_global_cooldown_enabled:
        return False
    return not reward.is_global_cooldown_enabled or setting["global_cooldown_seconds"] == reward.global_cooldown_seconds


def cooldown(reward: Reward) -> dict:
    if not reward.is_global_cooldown_enabled:
        return {"is_global_cooldown_enabled": False}
    return {"is_global_cooldown_enabled": True, "global_cooldown_seconds": reward.global_cooldown_seconds}


async def update_reward(client: httpx.AsyncClient, broadcaster: str, reward: str, changes: dict) -> None:
    await send(client, "PATCH", REWARDS_PATH, {"broadcaster_id": broadcaster, "id": reward}, changes)


async def subscribe_redemptions(client: httpx.AsyncClient, session_id: str, broadcaster: str, reward: str) -> None:
    subscription = {
        "type": REDEMPTION_EVENT,
        "version": "1",
        "condition": {"broadcaster_user_id": broadcaster, "reward_id": reward},
        "transport": {"method": "websocket", "session_id": session_id},
    }
    await send(client, "POST", SUBSCRIPTIONS_PATH, {}, subscription)


async def unfulfilled_redemptions(client: httpx.AsyncClient, broadcaster: str, reward: str) -> list[dict]:
    params = {
        "broadcaster_id": broadcaster,
        "reward_id": reward,
        "status": UNFULFILLED,
        "sort": "OLDEST",
        "first": BACKLOG_PAGE,
    }
    return (await send(client, "GET", REDEMPTIONS_PATH, params, None)).json()["data"]


async def close_redemption(
    client: httpx.AsyncClient, broadcaster: str, reward: str, redemption: str, status: str
) -> None:
    params = {"id": redemption, "broadcaster_id": broadcaster, "reward_id": reward}
    await send(client, "PATCH", REDEMPTIONS_PATH, params, {"status": status})

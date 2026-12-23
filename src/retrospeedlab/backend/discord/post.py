import json
from dataclasses import dataclass
from typing import Any

import httpx

from retrospeedlab.retry import transient_retry

DISCORD_API = "https://discord.com/api/v10"
REQUEST_TIMEOUT_SECONDS = 10.0
UPLOAD_TIMEOUT_SECONDS = 120.0
BRASS = 0xE6B85C
UTM_SOURCE = "discord"


@dataclass(slots=True, frozen=True)
class Announcement:
    channel: str
    role: str | None
    title: str
    text: str
    link: str


def message(announcement: Announcement) -> dict[str, object]:
    embed = {"title": announcement.title, "description": announcement.text, "url": announcement.link, "color": BRASS}
    if announcement.role is None:
        return {"allowed_mentions": {"parse": []}, "embeds": [embed]}
    return {
        "content": f"<@&{announcement.role}>",
        "allowed_mentions": {"roles": [announcement.role]},
        "embeds": [embed],
    }


@transient_retry
async def post(token: str, channel: str, body: dict[str, object]) -> None:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{DISCORD_API}/channels/{channel}/messages", headers={"Authorization": f"Bot {token}"}, json=body
        )
        response.raise_for_status()


@transient_retry
async def direct_channel(token: str, user: str) -> str:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{DISCORD_API}/users/@me/channels", headers={"Authorization": f"Bot {token}"}, json={"recipient_id": user}
        )
        response.raise_for_status()
    return response.json()["id"]


@transient_retry
async def post_message(token: str, channel: str, body: dict[str, object], attachment: tuple[str, bytes] | None) -> str:
    url, headers = f"{DISCORD_API}/channels/{channel}/messages", {"Authorization": f"Bot {token}"}
    async with httpx.AsyncClient(timeout=UPLOAD_TIMEOUT_SECONDS) as client:
        if attachment is None:
            response = await client.post(url, headers=headers, json=body)
        else:
            files = {"files[0]": attachment}
            response = await client.post(url, headers=headers, data={"payload_json": json.dumps(body)}, files=files)
        response.raise_for_status()
    return response.json()["id"]


# a message someone already deleted is fine, and one someone pinned stays
@transient_retry
async def delete_message(token: str, channel: str, message: str) -> None:
    url, headers = f"{DISCORD_API}/channels/{channel}/messages/{message}", {"Authorization": f"Bot {token}"}
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        found = await client.get(url, headers=headers)
        if found.status_code == httpx.codes.NOT_FOUND or found.raise_for_status().json()["pinned"]:
            return
        response = await client.delete(url, headers=headers)
    if response.status_code != httpx.codes.NOT_FOUND:
        response.raise_for_status()


@transient_retry
async def fetch(token: str, path: str, params: dict[str, str]) -> Any:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.get(f"{DISCORD_API}{path}", headers={"Authorization": f"Bot {token}"}, params=params)
        response.raise_for_status()
    return response.json()


@transient_retry
async def remove(token: str, channel: str, message: str) -> None:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.delete(
            f"{DISCORD_API}/channels/{channel}/messages/{message}", headers={"Authorization": f"Bot {token}"}
        )
    # a message someone removed first is gone already
    if response.status_code == httpx.codes.NOT_FOUND:
        return
    response.raise_for_status()


async def announce(token: str, announcement: Announcement) -> None:
    await post(token, announcement.channel, message(announcement))

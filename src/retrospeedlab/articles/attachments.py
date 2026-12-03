import json

from repo_steward.discord import Channel, client
from repo_steward.environment import redacted


def attach(channel: Channel, text: str, files: dict[str, bytes]) -> str:
    listed = [{"id": index, "filename": name} for index, name in enumerate(files)]
    payload: dict[str, object] = {"content": redacted(text), "attachments": listed, "allowed_mentions": {"parse": []}}
    uploads = {f"files[{index}]": (name, data) for index, (name, data) in enumerate(files.items())}
    with client(channel.token) as discord:
        response = discord.post(channel.messages, data={"payload_json": json.dumps(payload)}, files=uploads)
        response.raise_for_status()
    return str(response.json()["id"])

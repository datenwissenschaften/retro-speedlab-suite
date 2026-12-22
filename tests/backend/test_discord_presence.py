import asyncio
from unittest.mock import AsyncMock, Mock

import discord
import pytest
from discord.gateway import DiscordWebSocket

from retrospeedlab.backend.discord import presence


def test_presence_retries_after_first_gateway_connection_times_out(monkeypatch: pytest.MonkeyPatch) -> None:
    clients: list[discord.Client] = []
    websocket = Mock(spec=DiscordWebSocket)
    websocket.open = True
    websocket.close = AsyncMock()
    websocket.poll_event = AsyncMock(side_effect=asyncio.CancelledError)

    async def login(client: discord.Client, token: str) -> None:
        clients.append(client)

    async def connect_gateway(
        cls: type[DiscordWebSocket], client: discord.Client, **options: object
    ) -> DiscordWebSocket:
        assert options["initial"] is True
        if len(clients) == 1:
            raise TimeoutError
        assert clients[0].is_closed()
        return websocket

    monkeypatch.setattr(presence, "GATEWAY_RETRY_SECONDS", 0)
    monkeypatch.setattr(discord.Client, "login", login)
    monkeypatch.setattr(DiscordWebSocket, "from_client", classmethod(connect_gateway))
    monkeypatch.setattr(discord.client.ExponentialBackoff, "delay", lambda self: 0)

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(presence.stay_online("bot-token", None, presence.BotPresence(), "1001", "900"))

    assert len(clients) == 2
    assert all(client.is_closed() for client in clients)
    websocket.poll_event.assert_awaited_once()
    websocket.close.assert_awaited_once_with(code=1000)

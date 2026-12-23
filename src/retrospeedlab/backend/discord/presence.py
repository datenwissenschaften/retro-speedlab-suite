import discord
from discord import app_commands
from loguru import logger
from tenacity import AsyncRetrying, retry_if_exception, wait_fixed

from ..autonomy.commands import switch_commands
from ..maintainer.commands import SignView, sign_command
from ..twitch.chat_bridge import ChatBridge

WATCHING = "the AI speedrun live"
GATEWAY_RETRY_SECONDS = 5


def presence_client(bridge: ChatBridge | None, owner: str, guild: str) -> discord.Client:
    activity = discord.Activity(type=discord.ActivityType.watching, name=WATCHING)
    if bridge is None:
        client = discord.Client(intents=discord.Intents.none(), activity=activity)
    else:
        # message content is a privileged intent, so only the chat bridge asks for it
        client = discord.Client(intents=discord.Intents(guild_messages=True, message_content=True), activity=activity)
        client.event(bridge.on_message)
    owner_commands(client, owner, guild)
    return client


# the owner's commands: /pause, /resume and the signature of a wider ops table, by command or by its Sign button
def owner_commands(client: discord.Client, owner: str, guild: str) -> None:
    tree = app_commands.CommandTree(client)
    place = discord.Object(id=int(guild))
    switch_commands(tree, owner, place)
    sign_command(tree, owner, place)

    # a view needs the running event loop, which on_ready has
    async def on_ready() -> None:
        client.add_view(SignView(owner))
        try:
            await tree.sync(guild=place)
        except discord.HTTPException as error:
            logger.error(f"Discord: the owner's commands are not registered in the guild: {error!r}")

    client.event(on_ready)


class BotPresence:
    def __init__(self) -> None:
        self.client: discord.Client | None = None

    @property
    def online(self) -> bool:
        return self.client is not None and self.client.is_ready() and not self.client.is_closed()


async def stay_online(token: str, bridge: ChatBridge | None, presence: BotPresence, owner: str, guild: str) -> None:
    def initial_gateway_timeout(error: BaseException) -> bool:
        return (
            client.ws is None
            and isinstance(error, AttributeError)
            and error.obj is None
            and error.name == "sequence"
            and isinstance(error.__context__, TimeoutError)
        )

    async for attempt in AsyncRetrying(
        retry=retry_if_exception(initial_gateway_timeout),
        wait=wait_fixed(GATEWAY_RETRY_SECONDS),
        before_sleep=lambda _: logger.warning(
            "Discord: retrying presence after the initial gateway connection timed out"
        ),
        reraise=True,
    ):
        client = presence_client(bridge, owner, guild)
        presence.client = client
        with attempt:
            try:
                await client.start(token)
            except discord.DiscordException as error:
                logger.error(f"Discord: the bot cannot stay online: {error!r}")
            finally:
                await client.close()

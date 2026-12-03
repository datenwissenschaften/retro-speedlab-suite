import discord
from loguru import logger
from tenacity import AsyncRetrying, retry_if_exception, wait_fixed

WATCHING = "the AI speedrun live"
GATEWAY_RETRY_SECONDS = 5


def presence_client() -> discord.Client:
    activity = discord.Activity(type=discord.ActivityType.watching, name=WATCHING)
    return discord.Client(intents=discord.Intents.none(), activity=activity)


async def stay_online(token: str) -> None:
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
        client = presence_client()
        with attempt:
            try:
                await client.start(token)
            except discord.DiscordException as error:
                logger.error(f"Discord: the bot cannot stay online: {error!r}")
            finally:
                await client.close()

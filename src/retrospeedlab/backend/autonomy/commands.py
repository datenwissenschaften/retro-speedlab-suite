import asyncio

import discord
from discord import app_commands
from loguru import logger
from sqlalchemy.orm import Session

from ..database import engine
from .switch import PAUSE, PAUSED, RESUME, RUNNING, pressed

NOT_OWNER = "Only the owner pauses or resumes RetroSpeedLab."
PAUSE_ABOUT = "Hold every short, post, article and A/B winner until /resume"
RESUME_ABOUT = "Let shorts, posts, articles and A/B winners go out on their own again"


# the owner's one control: only their Discord account flips the switch
def switched(owner: str, user: str, action: str) -> str:
    if user != owner:
        logger.warning(f"Autonomy: Discord user {user} may not {action}")
        return NOT_OWNER
    with Session(engine) as session:
        return PAUSED if pressed(session, action) else RUNNING


async def answer(interaction: discord.Interaction, owner: str, action: str) -> None:
    said = await asyncio.to_thread(switched, owner, str(interaction.user.id), action)
    await interaction.response.send_message(said, ephemeral=said == NOT_OWNER)


def switch_commands(client: discord.Client, owner: str, guild: str) -> None:
    tree = app_commands.CommandTree(client)
    place = discord.Object(id=int(guild))

    @tree.command(name=PAUSE, description=PAUSE_ABOUT, guild=place)
    async def pause(interaction: discord.Interaction) -> None:
        await answer(interaction, owner, PAUSE)

    @tree.command(name=RESUME, description=RESUME_ABOUT, guild=place)
    async def resume(interaction: discord.Interaction) -> None:
        await answer(interaction, owner, RESUME)

    async def on_ready() -> None:
        try:
            await tree.sync(guild=place)
        except discord.HTTPException as error:
            logger.error(f"Discord: /pause and /resume are not registered in the guild: {error!r}")

    client.event(on_ready)

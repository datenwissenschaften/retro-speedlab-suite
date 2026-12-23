import asyncio
import time

import discord
import httpx
from discord import app_commands
from loguru import logger
from sqlalchemy.orm import Session

from ..database import engine
from .model import OpsAsk
from .ops import SIGN_COMMAND, SIGN_LABEL, SIGNING, asks_dropped, signed_table

NOT_OWNER = "Only the owner signs an ops table that widens the maintainer's powers."
SIGN_ABOUT = "Sign the ops table of a commit of main that widens the maintainer's powers"
COMMIT_ABOUT = "The full commit of main the backend asked you to sign"
SIGNED = "Signed the ops table of {commit} for {hosts}; each gate installs it within minutes."
NOT_SIGNED = "The ops table of {commit} is not signed: {error}"
NOT_OPEN = "This ask is no longer open: a newer table replaced it, or a table was signed since."


# the owner's signature for a table that widens the maintainer's powers; it still has to keep the backend's reach
def owner_signed(owner: str, user: str, commit: str) -> str:
    if user != owner:
        logger.warning(f"Maintainer: Discord user {user} may not sign an ops table")
        return NOT_OWNER
    with SIGNING, Session(engine) as session:
        try:
            signed = signed_table(session, commit, int(time.time()), by_owner=True)
        except (ValueError, KeyError, httpx.HTTPError) as error:
            logger.warning(f"Maintainer: the owner's ops table of {commit} is not signed: {error}")
            return NOT_SIGNED.format(commit=commit, error=error)
        hosts = ", ".join(kept.host for kept in signed) or "nobody new"
        session.commit()
        asks_dropped(session)
    logger.info(f"Maintainer: the owner signed the ops table of {commit} for {hosts}")
    return SIGNED.format(commit=commit, hosts=hosts)


# the Sign button on the backend's ask signs the commit it asked for
def pressed(owner: str, user: str, message: str) -> str:
    with Session(engine) as session:
        ask = session.get(OpsAsk, message)
    return NOT_OPEN if ask is None else owner_signed(owner, user, ask.commit)


# a persistent view: Discord sends the press of any ask's button here, also after a restart
class SignView(discord.ui.View):
    def __init__(self, owner: str) -> None:
        super().__init__(timeout=None)
        self.owner = owner

    @discord.ui.button(label=SIGN_LABEL, style=discord.ButtonStyle.success, custom_id=SIGN_COMMAND)
    async def sign(self, interaction: discord.Interaction, button: discord.ui.Button["SignView"]) -> None:
        if interaction.message is None:
            raise ValueError("Discord sent a press of the Sign button without its message")
        await interaction.response.defer(ephemeral=True, thinking=True)
        said = await asyncio.to_thread(pressed, self.owner, str(interaction.user.id), str(interaction.message.id))
        await interaction.followup.send(said, ephemeral=True)


def sign_command(tree: app_commands.CommandTree[discord.Client], owner: str, place: discord.Object) -> None:
    @tree.command(name=SIGN_COMMAND, description=SIGN_ABOUT, guild=place)
    @app_commands.describe(commit=COMMIT_ABOUT)
    async def sign(interaction: discord.Interaction, commit: str) -> None:
        # GitHub may take longer than the three seconds Discord waits for an answer
        await interaction.response.defer(ephemeral=True, thinking=True)
        said = await asyncio.to_thread(owner_signed, owner, str(interaction.user.id), commit)
        await interaction.followup.send(said, ephemeral=True)

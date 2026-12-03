from typing import Any

from loguru import logger
from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base, engine
from ..discord.post import post_message
from ..promotion.review import ACTION_ROW, BUTTON, GREEN, RED, UPDATE_MESSAGE, clicker, private_reply

SWITCH_ID = 1
PREFIX = "autonomy"
PAUSE = "pause"
RESUME = "resume"
PAUSES = {PAUSE: True, RESUME: False}
STARTS_PAUSED = False
RUNNING = (
    "**Autonomous publishing is on.** Shorts, posts, articles and experiment winners go out on their own once they "
    "pass the checks, the critic and the caps. Pause holds them all."
)
PAUSED = "**Autonomous publishing is paused.** Drafts keep coming; nothing goes out until Resume."


class AutonomySwitch(Base):
    __tablename__ = "autonomy_switch"

    id: Mapped[int] = mapped_column(primary_key=True)
    paused: Mapped[bool] = mapped_column(Boolean)
    message: Mapped[str | None] = mapped_column(String(40))


def the_switch(session: Session) -> AutonomySwitch:
    found = session.get(AutonomySwitch, SWITCH_ID)
    if found is None:
        raise LookupError("The autonomy switch is not set up")
    return found


def paused(session: Session) -> bool:
    return the_switch(session).paused


def switch_card(held: bool) -> dict[str, object]:
    label, action, style = ("Resume", RESUME, GREEN) if held else ("Pause", PAUSE, RED)
    button = {"type": BUTTON, "style": style, "label": label, "custom_id": f"{PREFIX}:{action}"}
    return {
        "content": PAUSED if held else RUNNING,
        "allowed_mentions": {"parse": []},
        "components": [{"type": ACTION_ROW, "components": [button]}],
    }


async def set_up_switch(token: str, channel: str) -> None:
    with Session(engine) as session:
        found = session.get(AutonomySwitch, SWITCH_ID)
        if found is None:
            found = AutonomySwitch(id=SWITCH_ID, paused=STARTS_PAUSED, message=None)
            session.add(found)
        if found.message is None:
            found.message = await post_message(token, channel, switch_card(found.paused), None)
            logger.info("Autonomy: the Pause card is in the channel")
        session.commit()


def is_switch_click(interaction: dict[str, Any]) -> bool:
    return interaction["data"]["custom_id"].startswith(f"{PREFIX}:")


def switched(session: Session, interaction: dict[str, Any], owner: str) -> dict[str, object]:
    user = clicker(interaction)
    if user != owner:
        logger.warning(f"Autonomy: Discord user {user} may not pause autonomous publishing")
        return private_reply("Only the owner pauses and resumes autonomous publishing.")
    action = interaction["data"]["custom_id"].removeprefix(f"{PREFIX}:")
    if action not in PAUSES:
        raise ValueError(f"Unknown autonomy button {action!r}")
    found = the_switch(session)
    found.paused = PAUSES[action]
    session.commit()
    logger.info(f"Autonomy: the owner pressed {action}")
    return {"type": UPDATE_MESSAGE, "data": switch_card(found.paused)}

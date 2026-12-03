from loguru import logger
from sqlalchemy import Boolean
from sqlalchemy.orm import Mapped, Session, mapped_column

from retrospeedlab.console import Component, button, card, text

from ..database import Base

SWITCH_ID = 1
SWITCH_CARD = "autonomy"
SWITCH_TITLE = "Autonomous publishing"
PAUSE = "pause"
RESUME = "resume"
PAUSES = {PAUSE: True, RESUME: False}
STARTS_PAUSED = False
RUNNING = (
    "Autonomous publishing is on. Shorts, posts, articles and experiment winners go out on their own once they "
    "pass the checks, the critic and the caps. Pause holds them all."
)
PAUSED = "Autonomous publishing is paused. Drafts keep coming; nothing goes out until Resume."


class AutonomySwitch(Base):
    __tablename__ = "autonomy_switch"

    id: Mapped[int] = mapped_column(primary_key=True)
    paused: Mapped[bool] = mapped_column(Boolean)


def the_switch(session: Session) -> AutonomySwitch:
    found = session.get(AutonomySwitch, SWITCH_ID)
    if found is None:
        raise LookupError("The autonomy switch is not set up")
    return found


def paused(session: Session) -> bool:
    return the_switch(session).paused


def switch_card(held: bool) -> list[Component]:
    label, action, variant = ("Resume", RESUME, "primary") if held else ("Pause", PAUSE, "default")
    return card([text("state", PAUSED if held else RUNNING, "body"), button(action, label, variant, action)])


def set_up_switch(session: Session) -> None:
    if session.get(AutonomySwitch, SWITCH_ID) is None:
        session.add(AutonomySwitch(id=SWITCH_ID, paused=STARTS_PAUSED))
        session.commit()
        logger.info("Autonomy: the switch is set up and running")


def pressed(session: Session, action: str) -> bool:
    if action not in PAUSES:
        raise ValueError(f"Unknown autonomy button {action!r}")
    found = the_switch(session)
    found.paused = PAUSES[action]
    session.commit()
    logger.info(f"Autonomy: the owner pressed {action}")
    return found.paused

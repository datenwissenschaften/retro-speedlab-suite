import time
from typing import Any

import httpx
from loguru import logger
from sqlalchemy.orm import Session

from ..promotion.review import clicker, private_reply
from .model import MaintainerClick
from .ops import APPROVE, DENY, ENABLE, owner_decided

PREFIX = "maintainer"
DEFERRED_UPDATE = 6


def is_maintainer_click(interaction: dict[str, Any]) -> bool:
    return interaction["data"]["custom_id"].startswith(f"{PREFIX}:")


def recorded_click(session: Session, interaction: dict[str, Any], owner: str) -> dict[str, object]:
    user = clicker(interaction)
    if user != owner:
        logger.warning(f"Maintainer: Discord user {user} may not act on the maintainer's queue")
        return private_reply("Only the owner works on the maintainer's queue.")
    _, surface, component = interaction["data"]["custom_id"].split(":")
    if not component.startswith((APPROVE, DENY, ENABLE)):
        recorded(session, interaction, surface, component)
        return {"type": DEFERRED_UPDATE}
    try:
        reply = owner_decided(session, component, int(time.time()))
    except (httpx.HTTPError, ValueError, KeyError) as error:
        logger.warning(f"Maintainer: {component} on {surface} changed nothing: {error!r}")
        return private_reply(f"Nothing changed: {error}")
    recorded(session, interaction, surface, component)
    return private_reply(reply)


def recorded(session: Session, interaction: dict[str, Any], surface: str, component: str) -> None:
    session.add(
        MaintainerClick(
            surface=surface, component=component, application=interaction["application_id"], token=interaction["token"]
        )
    )
    session.commit()
    logger.info(f"Maintainer: the owner clicked {component} on {surface}")

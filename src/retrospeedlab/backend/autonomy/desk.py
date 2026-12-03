import asyncio

import httpx
from loguru import logger
from sqlalchemy.orm import Session

from retrospeedlab.console import LONGEST_WAIT_SECONDS, Action, Console

from ..database import engine
from ..engagement.shipped import EXPERIMENT_PREFIX, SEEN
from .switch import PAUSES, SWITCH_CARD, SWITCH_TITLE, paused, pressed, switch_card

RETRY_SECONDS = 60


def show_switch(console: Console, held: bool) -> None:
    console.put(SWITCH_CARD, SWITCH_TITLE, False, switch_card(held))


def handle(console: Console, action: Action) -> None:
    if action.card == SWITCH_CARD and action.name in PAUSES:
        with Session(engine) as session:
            show_switch(console, pressed(session, action.name))
    elif action.card.startswith(EXPERIMENT_PREFIX) and action.name == SEEN:
        console.remove(action.card)
    else:
        logger.warning(f"The console sent {action.name} on {action.card}, which no card of the backend offers")


# the owner's presses on the backend's cards; each is taken once it is handled
def follow(console: Console, wait: int) -> None:
    for action in console.actions(wait):
        handle(console, action)
        console.taken(action.id)


async def follow_console(console: Console) -> None:
    shown = False
    while True:
        try:
            if not shown:
                with Session(engine) as session:
                    held = paused(session)
                await asyncio.to_thread(show_switch, console, held)
                shown = True
            await asyncio.to_thread(follow, console, LONGEST_WAIT_SECONDS)
        except httpx.HTTPError as error:
            logger.warning(f"The owner's console did not answer: {error!r}")
            await asyncio.sleep(RETRY_SECONDS)

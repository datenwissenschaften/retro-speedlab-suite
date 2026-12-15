import asyncio

import httpx
from loguru import logger
from sqlalchemy import String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from retrospeedlab.console import Component, Console, button, card, text
from retrospeedlab.experiments import EXPERIMENTS
from retrospeedlab.retry import transient

from ..autonomy.switch import paused
from ..database import Base, engine
from ..lakehouse.lake import ENGAGEMENT_EXPERIMENTS, rows
from .promotion import LAKE_ERRORS

SHIP_CHECK_SECONDS = 600
EXPERIMENT_PREFIX = "experiment-"
EXPERIMENT_TITLE = "A/B test"
SEEN = "seen"


class ExperimentWinner(Base):
    __tablename__ = "experiment_winners"

    experiment: Mapped[str] = mapped_column(String(80), primary_key=True)
    winner: Mapped[str] = mapped_column(String(80))


def winners() -> dict[str, str]:
    found = {row["experiment"]: row["winner"] for row in rows(ENGAGEMENT_EXPERIMENTS) if row["primary"]}
    promoted = {name: winner for name, winner in found.items() if winner is not None and name in EXPERIMENTS}
    for name, winner in promoted.items():
        if winner not in EXPERIMENTS[name].variants:
            raise ValueError(f"{name} has no variant {winner}, which the lake names as its winner")
    return promoted


def shipped(session: Session) -> dict[str, str]:
    return {row.experiment: row.winner for row in session.scalars(select(ExperimentWinner))}


def announcement(name: str, winner: str, known: dict[str, str]) -> str:
    if name in known:
        return f"🧪 A/B test {name}: back to {winner}, the data now favours it over {known[name]}."
    return f"🧪 A/B test {name}: {winner} wins and is now what everyone gets."


def card_of(experiment: str) -> str:
    return f"{EXPERIMENT_PREFIX}{experiment.replace('_', '-')}"


def winner_card(line: str) -> list[Component]:
    return card([text("shipped", line, "body"), button(SEEN, "Seen", "default", SEEN)])


def shipping_lines(session: Session, found: dict[str, str]) -> dict[str, str]:
    known = shipped(session)
    changed = {name: winner for name, winner in sorted(found.items()) if name not in known or known[name] != winner}
    for name, winner in changed.items():
        session.merge(ExperimentWinner(experiment=name, winner=winner))
    session.commit()
    return {name: announcement(name, winner, known) for name, winner in changed.items()}


async def ship_winners(console: Console) -> None:
    with Session(engine) as session:
        if paused(session):
            return
        try:
            lines = shipping_lines(session, winners())
        except LAKE_ERRORS as error:
            if transient(error):
                logger.warning(f"Experiments: the lake is unreachable, the next round ships the winners: {error!r}")
            else:
                logger.error(f"Experiments: no winner shipped, the lake's verdicts are unreadable: {error!r}")
            return
    for name, line in lines.items():
        logger.info(f"Experiments: {line}")
        try:
            await asyncio.to_thread(console.put, card_of(name), EXPERIMENT_TITLE, False, winner_card(line))
        except httpx.HTTPError as error:
            logger.warning(f"Experiments: the console card was not shown: {error!r}")


async def ship_regularly(console: Console) -> None:
    while True:
        await ship_winners(console)
        await asyncio.sleep(SHIP_CHECK_SECONDS)

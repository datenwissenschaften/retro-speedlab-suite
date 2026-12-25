import asyncio
from collections.abc import Awaitable, Callable

import httpx
from loguru import logger
from sqlalchemy import String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from retrospeedlab.experiments import EXPERIMENTS, PLAIN_NAMES
from retrospeedlab.retry import transient

from ..autonomy.switch import paused
from ..database import Base, engine
from ..lakehouse.lake import ENGAGEMENT_EXPERIMENTS, rows
from .promotion import LAKE_ERRORS

SHIP_CHECK_SECONDS = 600

Tell = Callable[[str], Awaitable[None]]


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
    plain = PLAIN_NAMES[name]
    now = plain.now.format(plain.variants[winner])
    if name in known:
        return f"🧪 {now} again: it does better than {plain.variants[known[name]]} now."
    return f"🧪 {now}: {plain.why}."


def shipping_lines(session: Session, found: dict[str, str]) -> dict[str, str]:
    known = shipped(session)
    changed = {name: winner for name, winner in sorted(found.items()) if name not in known or known[name] != winner}
    for name, winner in changed.items():
        session.merge(ExperimentWinner(experiment=name, winner=winner))
    session.commit()
    return {name: announcement(name, winner, known) for name, winner in changed.items()}


def winning_lines() -> dict[str, str]:
    with Session(engine) as session:
        return {} if paused(session) else shipping_lines(session, winners())


async def ship_winners(tell: Tell) -> None:
    # a hanging lake read must never freeze the event loop that answers every API request
    try:
        lines = await asyncio.to_thread(winning_lines)
    except LAKE_ERRORS as error:
        if transient(error):
            logger.warning(f"Experiments: the lake is unreachable, the next round ships the winners: {error!r}")
        else:
            logger.error(f"Experiments: no winner shipped, the lake's verdicts are unreadable: {error!r}")
        return
    for name, line in lines.items():
        logger.info(f"Experiments: {line}")
        try:
            await tell(line)
        except httpx.HTTPError as error:
            logger.warning(f"Experiments: the owner's channel did not hear it: {error!r}")


async def ship_regularly(tell: Tell) -> None:
    while True:
        await ship_winners(tell)
        await asyncio.sleep(SHIP_CHECK_SECONDS)

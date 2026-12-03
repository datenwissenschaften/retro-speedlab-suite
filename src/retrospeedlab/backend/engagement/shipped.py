import asyncio

import httpx
from loguru import logger
from sqlalchemy import String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from retrospeedlab.experiments import EXPERIMENTS

from ..autonomy.switch import paused
from ..database import Base, engine
from ..discord.post import post
from ..lakehouse.lake import ENGAGEMENT_EXPERIMENTS, rows
from .promotion import LAKE_ERRORS

SHIP_CHECK_SECONDS = 600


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


def shipping_lines(session: Session, found: dict[str, str]) -> list[str]:
    known = shipped(session)
    changed = {name: winner for name, winner in sorted(found.items()) if name not in known or known[name] != winner}
    for name, winner in changed.items():
        session.merge(ExperimentWinner(experiment=name, winner=winner))
    session.commit()
    return [announcement(name, winner, known) for name, winner in changed.items()]


async def ship_winners(token: str, channel: str) -> None:
    with Session(engine) as session:
        if paused(session):
            return
        try:
            lines = shipping_lines(session, winners())
        except LAKE_ERRORS as error:
            logger.error(f"Experiments: no winner shipped, the lake's verdicts are unreadable: {error!r}")
            return
    for line in lines:
        logger.info(f"Experiments: {line}")
        try:
            await post(token, channel, {"content": line, "allowed_mentions": {"parse": []}})
        except httpx.HTTPError as error:
            logger.warning(f"Experiments: the Discord line was not posted: {error!r}")


async def ship_regularly(token: str, channel: str) -> None:
    while True:
        await ship_winners(token, channel)
        await asyncio.sleep(SHIP_CHECK_SECONDS)

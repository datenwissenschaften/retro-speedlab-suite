import asyncio
from datetime import datetime, timedelta

import httpx
from loguru import logger
from sqlalchemy import String, delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..alerts.rules import MinutesRule
from ..database import Base, engine, utc_now
from ..discord.post import direct_channel, post
from .inventory import SERVERS
from .system import HostSystem

CHECK_SECONDS = 60
EXPECTED = (httpx.HTTPError, SQLAlchemyError)
# the units the maintainer's start-unit verb may start again, as core_unit in deploy/ops/verbs.toml
CORE_UNITS = ("nginx", "docker", "containerd", "cron", "dokku-event-listener", "systemd-resolved")
STOPPED = ("inactive", "failed")

Key = tuple[str, str]


# kept in the database, so a restart while a unit is stopped neither announces it again nor misses its start
class StoppedUnit(Base):
    __tablename__ = "stopped_units"

    host: Mapped[str] = mapped_column(String(64), primary_key=True)
    unit: Mapped[str] = mapped_column(String(64), primary_key=True)


def stopped_now() -> set[Key]:
    with Session(engine) as session:
        reports = session.execute(select(HostSystem.host, HostSystem.report)).all()
    return {
        (host, unit["name"])
        for host, report in reports
        for unit in report["units"]
        if unit["name"] in CORE_UNITS and unit["state"] in STOPPED
    }


def announced() -> set[Key]:
    with Session(engine) as session:
        return {(host, unit) for host, unit in session.execute(select(StoppedUnit.host, StoppedUnit.unit))}


def remember(key: Key, stopped: bool) -> None:
    host, unit = key
    with Session(engine) as session:
        if stopped:
            session.add(StoppedUnit(host=host, unit=unit))
        else:
            session.execute(delete(StoppedUnit).where(StoppedUnit.host == host, StoppedUnit.unit == unit))
        session.commit()


# the host reports reach the backend on Mado, so a stopped nginx on Kura is told even while Bugsink behind it is dark
class StoppedUnitWatch:
    def __init__(self, rule: MinutesRule, token: str, owner: str) -> None:
        self.rule = rule
        self.token = token
        self.owner = owner
        self.since: dict[Key, datetime] = {}

    def lasting(self, stopped: set[Key], now: datetime) -> set[Key]:
        self.since = {key: self.since[key] if key in self.since else now for key in stopped}
        return {key for key, since in self.since.items() if now - since >= timedelta(minutes=self.rule.minutes)}

    async def check(self, now: datetime) -> None:
        stopped = await asyncio.to_thread(stopped_now)
        told = await asyncio.to_thread(announced)
        changes = [
            (
                (host, unit),
                True,
                f"🔴 **{self.rule.title}:** {unit} on {host}, the {SERVERS[host]}, has been stopped for "
                f"{self.rule.minutes} min",
            )
            for host, unit in sorted(self.lasting(stopped, now) - told)
        ] + [
            ((host, unit), False, f"🟢 {unit} on {host}, the {SERVERS[host]}, runs again")
            for host, unit in sorted(told - stopped)
        ]
        if not changes:
            return
        channel = await direct_channel(self.token, self.owner)
        for key, down, text in changes:
            # an error reaches Bugsink, where the maintainer picks it up and starts the unit again
            (logger.error if down else logger.info)(text)
            await post(self.token, channel, {"content": text, "allowed_mentions": {"parse": []}})
            await asyncio.to_thread(remember, key, down)


async def watch_stopped_units(watch: StoppedUnitWatch) -> None:
    while True:
        await asyncio.sleep(CHECK_SECONDS)
        try:
            await watch.check(utc_now())
        except EXPECTED as error:
            logger.error(f"The stopped unit watch failed: {error!r}")

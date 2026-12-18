import asyncio
from datetime import datetime, timedelta

import httpx
from loguru import logger
from sqlalchemy import String, delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..alerts.rules import MinutesRule
from ..database import Base, as_utc, engine, utc_now
from ..discord.post import direct_channel, post
from .inventory import SERVERS, HostApps
from .model import HostReport
from .system import HostSystem

CHECK_SECONDS = 60
EXPECTED = (httpx.HTTPError, SQLAlchemyError)
REPORTS = (
    (HostReport.host, HostReport.measured_at),
    (HostApps.host, HostApps.received_at),
    (HostSystem.host, HostSystem.received_at),
)


# kept in the database, so a restart during a silence neither announces it again nor misses its end
class SilentHost(Base):
    __tablename__ = "silent_hosts"

    host: Mapped[str] = mapped_column(String(64), primary_key=True)


def announced() -> set[str]:
    with Session(engine) as session:
        return set(session.scalars(select(SilentHost.host)))


def remember(host: str, silent: bool) -> None:
    with Session(engine) as session:
        if silent:
            session.add(SilentHost(host=host))
        else:
            session.execute(delete(SilentHost).where(SilentHost.host == host))
        session.commit()


def last_heard() -> dict[str, datetime]:
    with Session(engine) as session:
        heard = [(host, as_utc(at)) for columns in REPORTS for host, at in session.execute(select(*columns))]
    return {host: max(at for name, at in heard if name == host) for host, _ in heard}


# Bugsink and Uptime Kuma run on Kura, so a server's silence goes straight to the owner on Discord
class SilenceWatch:
    def __init__(self, rule: MinutesRule, token: str, owner: str, started: datetime) -> None:
        self.rule = rule
        self.token = token
        self.owner = owner
        self.started = started

    def quiet(self, now: datetime) -> dict[str, timedelta]:
        heard = last_heard()
        gaps = {host: now - (heard[host] if host in heard else self.started) for host in SERVERS}
        return {host: gap for host, gap in gaps.items() if gap > timedelta(minutes=self.rule.minutes)}

    async def check(self, now: datetime) -> None:
        quiet = await asyncio.to_thread(self.quiet, now)
        told = await asyncio.to_thread(announced)
        changes = [
            (
                host,
                True,
                f"🔴 **{self.rule.title}:** {host}, the {SERVERS[host]}, has sent nothing for "
                f"{quiet[host] // timedelta(minutes=1)} min",
            )
            for host in sorted(quiet.keys() - told)
        ] + [(host, False, f"🟢 {host}, the {SERVERS[host]}, reports again") for host in sorted(told - quiet.keys())]
        if not changes:
            return
        channel = await direct_channel(self.token, self.owner)
        for host, silent, text in changes:
            logger.warning(text)
            await post(self.token, channel, {"content": text, "allowed_mentions": {"parse": []}})
            await asyncio.to_thread(remember, host, silent)


async def watch_silence(watch: SilenceWatch) -> None:
    while True:
        await asyncio.sleep(CHECK_SECONDS)
        try:
            await watch.check(utc_now())
        except EXPECTED as error:
            logger.error(f"The server silence watch failed: {error!r}")

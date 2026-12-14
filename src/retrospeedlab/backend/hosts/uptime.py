from datetime import datetime, timedelta
from statistics import fmean
from typing import Any, Literal

from pydantic import NonNegativeInt
from sqlalchemy import JSON, DateTime, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base, as_utc
from .model import Domain, Frozen, Percent
from .system import Text

# Kura reads Uptime Kuma every five minutes; three missed reads mean its numbers are stale.
STALE_AFTER = timedelta(minutes=15)
DOWN = "down"


class Monitor(Frozen):
    name: Text
    domain: Domain | None
    status: Literal["up", "down", "pending", "maintenance", "paused"]
    day_percent: Percent
    month_percent: Percent


class UptimeReport(Frozen):
    monitors: list[Monitor]


class ServerUptime(Frozen):
    monitors: NonNegativeInt
    down: NonNegativeInt
    day_percent: Percent
    month_percent: Percent


class Uptime(Frozen):
    reported_at: datetime
    stale: bool
    others: list[Monitor]


class HostUptime(Base):
    __tablename__ = "host_uptime"

    host: Mapped[str] = mapped_column(String(64), primary_key=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    monitors: Mapped[list[dict[str, Any]]] = mapped_column(JSON)


def latest(session: Session) -> HostUptime | None:
    return session.scalars(select(HostUptime).order_by(HostUptime.received_at.desc())).first()


def reported(row: HostUptime | None) -> list[Monitor]:
    return [] if row is None else [Monitor.model_validate(monitor) for monitor in row.monitors]


def watching(domains: set[str], monitors: list[Monitor]) -> list[Monitor]:
    return [monitor for monitor in monitors if monitor.domain in domains]


def summary(monitors: list[Monitor]) -> ServerUptime | None:
    if not monitors:
        return None
    return ServerUptime(
        monitors=len(monitors),
        down=sum(monitor.status == DOWN for monitor in monitors),
        day_percent=fmean(monitor.day_percent for monitor in monitors),
        month_percent=fmean(monitor.month_percent for monitor in monitors),
    )


def uptime(row: HostUptime | None, others: list[Monitor], now: datetime) -> Uptime | None:
    if row is None:
        return None
    received = as_utc(row.received_at)
    return Uptime(reported_at=received, stale=now - received >= STALE_AFTER, others=others)

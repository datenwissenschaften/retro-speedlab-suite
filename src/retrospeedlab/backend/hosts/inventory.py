from datetime import datetime, timedelta
from typing import Annotated, Any

from pydantic import Field, NonNegativeFloat, NonNegativeInt
from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, as_utc
from .model import Frozen
from .system import HostSystem, SystemReport

# Each server reports every minute; three missed reports mean it is off.
OFFLINE_AFTER = timedelta(minutes=3)
SERVERS = {"mado": "web server", "kura": "data server", "kamado": "GPU server"}

AppName = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]*$", max_length=64)]
Domain = Annotated[str, Field(pattern=r"^[A-Za-z0-9.*-]+$", max_length=253)]


class App(Frozen):
    name: AppName
    running: bool
    processes: NonNegativeInt
    cpu_percent: NonNegativeFloat
    memory_bytes: NonNegativeInt
    domains: list[Domain]


class AppsReport(Frozen):
    apps: list[App]


class System(SystemReport):
    reported_at: datetime
    stale: bool


class Server(Frozen):
    host: str
    role: str
    online: bool
    reported_at: datetime | None
    apps: list[App]
    system: System | None


class HostApps(Base):
    __tablename__ = "host_apps"

    host: Mapped[str] = mapped_column(String(64), primary_key=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    apps: Mapped[list[dict[str, Any]]] = mapped_column(JSON)


def system(report: HostSystem | None, now: datetime) -> System | None:
    if report is None:
        return None
    received = as_utc(report.received_at)
    return System.model_validate({**report.report, "reported_at": received, "stale": now - received >= OFFLINE_AFTER})


def server(host: str, apps: HostApps | None, report: HostSystem | None, now: datetime) -> Server:
    shown = system(report, now)
    if apps is None:
        return Server(host=host, role=SERVERS[host], online=False, reported_at=None, apps=[], system=shown)
    received = as_utc(apps.received_at)
    listed = [App.model_validate(app) for app in apps.apps]
    online = now - received < OFFLINE_AFTER
    return Server(host=host, role=SERVERS[host], online=online, reported_at=received, apps=listed, system=shown)

from datetime import datetime, timedelta
from typing import Annotated, Any

from pydantic import Field, NonNegativeFloat, NonNegativeInt
from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from ..config import STOPPED_ON_PURPOSE
from ..database import Base, as_utc
from .model import Domain, Frozen, HostMetrics, HostReport
from .system import HostSystem, SystemReport
from .uptime import Monitor, ServerUptime, summary, watching

# Each server reports every minute; three missed reports mean it is off.
OFFLINE_AFTER = timedelta(minutes=3)
SERVERS = {"mado": "web server", "kura": "data server", "kamado": "GPU server", "torii": "home server"}

AppName = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]*$", max_length=64)]


class App(Frozen):
    name: AppName
    running: bool
    processes: NonNegativeInt
    cpu_percent: NonNegativeFloat
    memory_bytes: NonNegativeInt
    domains: list[Domain]


class ListedApp(App):
    stopped_on_purpose: bool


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
    metrics: HostMetrics | None
    apps: list[ListedApp]
    system: System | None
    monitors: list[Monitor]
    uptime: ServerUptime | None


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


def server(
    host: str,
    measured: HostReport | None,
    apps: HostApps | None,
    report: HostSystem | None,
    monitors: list[Monitor],
    now: datetime,
) -> Server:
    shown = system(report, now)
    metrics = None if measured is None else HostMetrics.model_validate(measured.metrics)
    if apps is None:
        return Server(
            host=host,
            role=SERVERS[host],
            online=False,
            reported_at=None,
            metrics=metrics,
            apps=[],
            system=shown,
            monitors=[],
            uptime=None,
        )
    received = as_utc(apps.received_at)
    listed = [
        ListedApp.model_validate({**app, "stopped_on_purpose": app["name"] in STOPPED_ON_PURPOSE}) for app in apps.apps
    ]
    watched = watching({domain for app in listed if app.running for domain in app.domains}, monitors)
    return Server(
        host=host,
        role=SERVERS[host],
        online=now - received < OFFLINE_AFTER,
        reported_at=received,
        metrics=metrics,
        apps=listed,
        system=shown,
        monitors=watched,
        uptime=summary(watched),
    )

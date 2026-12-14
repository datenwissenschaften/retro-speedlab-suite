from datetime import datetime
from typing import Annotated, Any

from pydantic import AwareDatetime, Field, NonNegativeInt
from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from .model import Frozen

Name = Annotated[str, Field(pattern=r"^[A-Za-z0-9@._:+-]+$", max_length=128)]
# a cron entry is free text: its name and schedule are only shown, never parsed
Text = Annotated[str, Field(min_length=1, max_length=128)]


class Service(Frozen):
    name: Name
    plugin: Name
    running: bool
    data_bytes: NonNegativeInt
    links: list[Name]


class Unit(Frozen):
    name: Name
    state: Name
    # None: an agent that predates reporting UnitFileState
    enabled: bool | None = None


class Timer(Frozen):
    name: Name
    last_run: AwareDatetime | None
    result: Name


class Job(Frozen):
    name: Text
    schedule: Text
    last_run: AwareDatetime | None
    failed: bool | None


class SystemReport(Frozen):
    services: list[Service]
    units: list[Unit]
    timers: list[Timer]
    jobs: list[Job]


class HostSystem(Base):
    __tablename__ = "host_systems"

    host: Mapped[str] = mapped_column(String(64), primary_key=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    report: Mapped[dict[str, Any]] = mapped_column(JSON)

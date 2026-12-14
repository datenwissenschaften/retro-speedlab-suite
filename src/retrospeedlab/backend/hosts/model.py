from datetime import datetime
from typing import Annotated, Any

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, NonNegativeFloat, NonNegativeInt, PositiveInt
from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base

Percent = Annotated[float, Field(ge=0, le=100)]
Domain = Annotated[str, Field(pattern=r"^[A-Za-z0-9.*-]+$", max_length=253)]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Disk(Frozen):
    percent: Percent
    used_bytes: NonNegativeInt
    total_bytes: PositiveInt


class Gpu(Frozen):
    index: NonNegativeInt
    name: str
    utilization_percent: Percent
    memory_used_bytes: NonNegativeInt
    memory_total_bytes: PositiveInt
    temperature_celsius: NonNegativeFloat
    power_watts: NonNegativeFloat


class HostMetrics(Frozen):
    measured_at: AwareDatetime
    disks: Annotated[dict[str, Disk], Field(min_length=1)]
    memory_percent: Percent
    memory_used_bytes: NonNegativeInt
    memory_total_bytes: PositiveInt
    load_1: NonNegativeFloat
    load_5: NonNegativeFloat
    load_15: NonNegativeFloat
    cpus: PositiveInt
    cpu_percent: Percent
    gpus: list[Gpu]

    @property
    def fullest_disk(self) -> str:
        return max(self.disks, key=lambda name: self.disks[name].percent)


class HostReport(Base):
    __tablename__ = "host_metrics"

    host: Mapped[str] = mapped_column(String(64), primary_key=True)
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON)


def lake_payload(host: str, metrics: HostMetrics) -> dict[str, Any]:
    fullest = metrics.fullest_disk
    return {
        "host": host,
        "measured_at": metrics.measured_at.isoformat(),
        "disk_percent": metrics.disks[fullest].percent,
        "fullest_disk": fullest,
        "memory_percent": metrics.memory_percent,
        "memory_used_bytes": metrics.memory_used_bytes,
        "memory_total_bytes": metrics.memory_total_bytes,
        "load_1": metrics.load_1,
        "load_5": metrics.load_5,
        "load_15": metrics.load_15,
        "cpus": metrics.cpus,
        "cpu_percent": metrics.cpu_percent,
        "gpus": [gpu.model_dump() for gpu in metrics.gpus],
    }


def host_report(host: str, metrics: HostMetrics) -> HostReport:
    return HostReport(host=host, measured_at=metrics.measured_at, metrics=metrics.model_dump(mode="json"))

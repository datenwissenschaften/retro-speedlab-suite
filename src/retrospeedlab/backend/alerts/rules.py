from enum import StrEnum
from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, NonNegativeFloat, PositiveInt

from ..config import UPTIME_URL

SETTINGS_FILE = Path(__file__).resolve().parents[1] / "alerts.yaml"


class Severity(StrEnum):
    CRITICAL = "critical"
    WARNING = "warning"


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Rule(Frozen):
    title: str
    severity: Severity


class MinutesRule(Rule):
    minutes: PositiveInt


class QualityRule(Rule):
    hours: PositiveInt


class SpikeRule(Rule):
    factor: Annotated[float, Field(gt=1)]
    days: PositiveInt
    min_usd: NonNegativeFloat


class Rules(Frozen):
    runner_silent: MinutesRule
    stream_lag: MinutesRule
    airflow_failed: Rule
    quality_failed: QualityRule
    host_silent: MinutesRule
    unit_stopped: MinutesRule
    monitor_down: Rule
    lab_cost_spike: SpikeRule
    relay_stopped: MinutesRule
    stream_offline: MinutesRule
    stream_frozen: MinutesRule
    stream_reloaded: MinutesRule
    search_crash_loop: MinutesRule
    ci_failed: Rule
    security_alert: Rule
    kuma_alert: Rule


class UptimePage(Frozen):
    url: str
    page: str


class AlertSettings(Frozen):
    check_seconds: PositiveInt
    uptime: UptimePage
    rules: Rules


def parse_alerts(text: str, uptime_url: str) -> AlertSettings:
    document = yaml.safe_load(text)
    document["uptime"]["url"] = uptime_url
    return AlertSettings.model_validate(document)


ALERTS = parse_alerts(SETTINGS_FILE.read_text(encoding="utf-8"), UPTIME_URL)

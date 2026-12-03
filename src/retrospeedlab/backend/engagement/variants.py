from collections.abc import Callable
from datetime import datetime

from experimentation_toolkit import hashed_variant, switchback_block, switchback_variant
from pydantic import BaseModel
from sqlalchemy.orm import Session

from retrospeedlab.experiments import BLOCK_MINUTES, EXPERIMENTS, Experiment, Scope

from ..database import engine
from ..lakehouse.lake import EXPERIMENT_PLAN, rows
from .settings import SCOPE_SWITCHES, EngagementSettings
from .shipped import shipped

QUEUED = "queued"


class VisitVariants(BaseModel):
    variants: dict[str, str]


class StreamVariants(BaseModel):
    variants: dict[str, str]
    until: datetime


def running(plan: dict[str, str], name: str) -> bool:
    return name in plan and plan[name] != QUEUED


def assigned(settings: EngagementSettings, scope: Scope, pick: Callable[[str, Experiment], str]) -> dict[str, str]:
    if not settings.on(SCOPE_SWITCHES[scope]):
        return {}
    plan = {row["experiment"]: row["status"] for row in rows(EXPERIMENT_PLAN)}
    with Session(engine) as session:
        won = shipped(session)
    return {
        name: won[name] if name in won else pick(name, experiment)
        for name, experiment in EXPERIMENTS.items()
        if experiment.scope is scope and (name in won or running(plan, name))
    }


def visit_variants(settings: EngagementSettings, visit: str) -> VisitVariants:
    variants = assigned(
        settings,
        Scope.VISIT,
        lambda name, experiment: hashed_variant(experiment=name, variants=experiment.variants, unit=visit),
    )
    return VisitVariants(variants=variants)


def stream_variants(settings: EngagementSettings, now: datetime) -> StreamVariants:
    block = switchback_block(now, minutes=BLOCK_MINUTES)
    variants = assigned(
        settings,
        Scope.TIME,
        lambda name, experiment: switchback_variant(experiment=name, variants=experiment.variants, block=block),
    )
    return StreamVariants(variants=variants, until=block.end)


def stream_variant(settings: EngagementSettings, experiment: str, now: datetime) -> str:
    active = stream_variants(settings, now).variants
    return active[experiment] if experiment in active else EXPERIMENTS[experiment].control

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


# only the tested variants go out with views and goals; a shipped winner shows but is no longer a test
class VisitVariants(BaseModel):
    variants: dict[str, str]
    shipped: dict[str, str]


class StreamVariants(BaseModel):
    variants: dict[str, str]
    shipped: dict[str, str]
    until: datetime


def running(plan: dict[str, str], name: str) -> bool:
    return name in plan and plan[name] != QUEUED


def assigned(
    settings: EngagementSettings, scope: Scope, pick: Callable[[str, Experiment], str]
) -> tuple[dict[str, str], dict[str, str]]:
    if not settings.on(SCOPE_SWITCHES[scope]):
        return {}, {}
    plan = {row["experiment"]: row["status"] for row in rows(EXPERIMENT_PLAN)}
    with Session(engine) as session:
        won = shipped(session)
    scoped = {name: experiment for name, experiment in EXPERIMENTS.items() if experiment.scope is scope}
    tested = {
        name: pick(name, experiment) for name, experiment in scoped.items() if name not in won and running(plan, name)
    }
    return tested, {name: winner for name, winner in won.items() if name in scoped}


def visit_variants(settings: EngagementSettings, visit: str) -> VisitVariants:
    tested, won = assigned(
        settings,
        Scope.VISIT,
        lambda name, experiment: hashed_variant(experiment=name, variants=experiment.variants, unit=visit),
    )
    return VisitVariants(variants=tested, shipped=won)


def stream_variants(settings: EngagementSettings, now: datetime) -> StreamVariants:
    block = switchback_block(now, minutes=BLOCK_MINUTES)
    tested, won = assigned(
        settings,
        Scope.TIME,
        lambda name, experiment: switchback_variant(experiment=name, variants=experiment.variants, block=block),
    )
    return StreamVariants(variants=tested, shipped=won, until=block.end)


def stream_variant(settings: EngagementSettings, experiment: str, now: datetime) -> str:
    answer = stream_variants(settings, now)
    active = answer.variants | answer.shipped
    return active[experiment] if experiment in active else EXPERIMENTS[experiment].control

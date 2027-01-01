import base64
from typing import Any

from ..highscores.model import Highscore, LevelRun
from ..kofi.payment import Donation
from ..kofi.thanks import MESSAGE_LIMIT, NAME_LIMIT, shown
from ..lab_runs.model import LabRun, LabRunSource
from ..reports.model import Report


def lab_run_payload(run: LabRun) -> dict[str, Any]:
    source = LabRunSource.model_validate(run, from_attributes=True)
    return {"game": run.game, "major": run.major, "stamp": run.stamp, **source.model_dump(mode="json")}


def report_payload(report: Report) -> dict[str, Any]:
    return {
        "id": report.id,
        "game": report.game,
        "name": report.name,
        "headline": report.headline,
        "lines": report.lines,
        "created": report.created.isoformat(),
        "updated": report.updated.isoformat(),
    }


def highscore_payload(highscore: Highscore) -> dict[str, Any]:
    return {
        "id": highscore.id,
        "game": highscore.game,
        "version": highscore.version,
        "name": highscore.name,
        "frames": highscore.frames,
        "set_at": highscore.set_at.isoformat(),
        "inputs": base64.b64encode(highscore.inputs).decode("ascii"),
    }


def level_run_payload(run: LevelRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "game": run.game,
        "version": run.version,
        "name": run.name,
        "level": run.level,
        "frames": run.frames,
        "set_at": run.set_at.isoformat(),
    }


def donation_payload(donation: Donation) -> dict[str, Any]:
    return {
        "message_id": donation.message_id,
        "at": donation.at.isoformat(),
        "kind": donation.kind,
        "public": donation.public,
        "name": shown(donation.name, NAME_LIMIT),
        "message": shown(donation.message, MESSAGE_LIMIT),
        "amount": float(donation.amount),
        "currency": donation.currency,
        "subscription_payment": donation.subscription_payment,
        "first_payment": donation.first_payment,
    }


def lab_run_key(run: LabRun) -> str:
    return f"{run.game}/{run.stamp}"


def report_key(report: Report) -> str:
    return f"{report.game}/{report.name}"

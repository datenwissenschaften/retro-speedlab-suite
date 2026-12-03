from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from retrospeedlab.engine.atomic import OWNER_ONLY
from retrospeedlab.runner.settings import RunnerSettings
from retrospeedlab.search.settings import SearchTurn
from retrospeedlab.search.speedrun.hints import hints_path

GAME_CONFIG = "config.yaml"
LAB_CONFIG = "lab.yaml"
GAME_PATHS = {"models": "models", "cache": "cache", "lab_run": ".lab-run"}
NO_HINTS = "[]"


@dataclass(slots=True, frozen=True)
class Slot:
    featured: bool
    policy: bool


OFF_TURN = Slot(featured=False, policy=False)


def game_config(
    settings: RunnerSettings, slug: str, slot: Slot, workers: dict[str, int], turn: SearchTurn | None
) -> dict[str, Any]:
    search = settings.search
    return {
        **search.model_dump(mode="json"),
        "paths": {"collection": str(settings.collection), **GAME_PATHS},
        "training": {"game": slug},
        "ui": {**search.ui.model_dump(), "live": slot.featured},
        "speedrun": {
            **search.speedrun.model_dump(),
            **workers,
            "policy": slot.policy,
            "turn": None if turn is None else turn.model_dump(),
        },
    }


def write_game_config(
    settings: RunnerSettings,
    slug: str,
    slot: Slot,
    workers: dict[str, int],
    turn: SearchTurn | None,
    name: str,
) -> Path:
    path = settings.working / slug / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(mode=OWNER_ONLY)
    config = game_config(settings, slug, slot, workers, turn)
    path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    start_without_hints(path)
    return path


def start_without_hints(config: Path) -> None:
    hints = hints_path(config)
    if not hints.is_file():
        hints.write_text(NO_HINTS, encoding="utf-8")

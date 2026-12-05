import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from loguru import logger
from pytest_bdd import given, scenarios, then, when

from retrospeedlab.search.policy import trainer as trainer_module
from tests.search.fakes import FakeWrapper, write_config

scenarios("features/policy_crash_is_reported.feature")

EMULATORS_DIED = "the emulators died"


@dataclass(slots=True)
class Training:
    error: EOFError | None
    errors: list[str]


@given("a policy whose emulators die as it starts training", target_fixture="training")
def dying_emulators(monkeypatch: pytest.MonkeyPatch) -> Training:
    def emulators(*args: object, **kwargs: object) -> None:
        raise EOFError(EMULATORS_DIED)

    def started(output: Path) -> bool:
        return True

    def logging_kept(level: str) -> None:
        return None

    monkeypatch.setattr(trainer_module, "SubprocVecEnv", emulators)
    monkeypatch.setattr(trainer_module, "wait_for_start", started)
    monkeypatch.setattr(trainer_module, "setup_logging", logging_kept)
    return Training(None, [])


@when("the policy trains")
def trains(training: Training, tmp_path: Path) -> None:
    logger.add(training.errors.append, level="ERROR", format="{message}")
    try:
        trainer_module.train_policy_forever(FakeWrapper, write_config(tmp_path))
    except EOFError as error:
        training.error = error
    finally:
        # the policy adds its own log file, which must not outlive the test
        logger.remove()
        logger.add(sys.stderr)


@then("the policy stops with the emulators' error")
def stops(training: Training) -> None:
    assert isinstance(training.error, EOFError)


@then("the log says at error level that the policy raised and stops, with the error")
def says(training: Training) -> None:
    assert len(training.errors) == 1
    assert "The policy raised and stops" in training.errors[0] and EMULATORS_DIED in training.errors[0]

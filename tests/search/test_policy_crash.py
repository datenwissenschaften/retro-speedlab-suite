import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
import torch
from loguru import logger
from pytest_bdd import given, scenarios, then, when

from retrospeedlab.search.policy import trainer as trainer_module
from retrospeedlab.search.policy.prior import POLICY_FILE
from retrospeedlab.search.settings import load_config
from retrospeedlab.search.speedrun.paths import tas_dir
from tests.search.fakes import FakeWrapper, write_config
from tests.search.killed_emulator import KilledOnceEnv

scenarios("features/policy_crash_is_reported.feature")

EMULATORS_DIED = "the emulators died"
# the first round is killed, the second collects whole episodes and the third exports what it learned
ROUNDS = 3


@dataclass(slots=True)
class Training:
    error: EOFError | ConnectionResetError | None
    errors: list[str]
    warnings: list[str]
    rounds: list[bool]


@given("a policy whose emulators die as it starts training", target_fixture="training")
def dying_emulators(monkeypatch: pytest.MonkeyPatch) -> Training:
    def emulators(*args: object, **kwargs: object) -> None:
        raise EOFError(EMULATORS_DIED)

    monkeypatch.setattr(trainer_module, "SubprocVecEnv", emulators)
    return started_training(monkeypatch, [])


def started_training(monkeypatch: pytest.MonkeyPatch, rounds: list[bool]) -> Training:
    def started(output: Path) -> bool:
        return True

    def logging_kept(level: str) -> None:
        return None

    monkeypatch.setattr(trainer_module, "wait_for_start", started)
    monkeypatch.setattr(trainer_module, "setup_logging", logging_kept)
    return Training(None, [], [], rounds)


@given("a training policy whose emulator the system kills", target_fixture="training")
def killed_emulator(monkeypatch: pytest.MonkeyPatch) -> Training:
    training = started_training(monkeypatch, [True] * ROUNDS)

    def alive() -> bool:
        return bool(training.rounds) and training.rounds.pop()

    def cpu() -> torch.device:
        return torch.device("cpu")

    monkeypatch.setattr(trainer_module, "PolicyEnv", KilledOnceEnv)
    monkeypatch.setattr(trainer_module, "speedrun_alive", alive)
    monkeypatch.setattr(trainer_module, "gpu", cpu)
    monkeypatch.setattr(trainer_module, "ROLLOUT_DECISIONS", 32)
    monkeypatch.setattr(trainer_module, "MINIBATCH", 16)
    return training


@when("the policy trains")
def trains(training: Training, tmp_path: Path) -> None:
    logger.add(training.errors.append, level="ERROR", format="{message}")
    logger.add(training.warnings.append, filter=lambda record: record["level"].name == "WARNING", format="{message}")
    try:
        trainer_module.train_policy_forever(FakeWrapper, write_config(tmp_path))
    except (EOFError, ConnectionResetError) as error:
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


@then("the policy starts its emulators again and trains on")
def trains_on(training: Training, tmp_path: Path) -> None:
    assert training.error is None and training.errors == []
    assert training.rounds == []
    assert (tas_dir(load_config(tmp_path / "config.yaml")) / POLICY_FILE).is_file()


@then("the log says which signal ended the emulator")
def says_signal(training: Training) -> None:
    assert any("SIGKILL" in warning and "start again" in warning for warning in training.warnings)

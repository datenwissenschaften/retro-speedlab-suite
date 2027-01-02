from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import gymnasium
import numpy as np
import pytest
import torch
from gymnasium import spaces
from pytest_bdd import given, scenarios, then, when
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv

from retrospeedlab.search.policy import trainer as trainer_module
from tests.search.fakes import FakeWrapper, write_config

scenarios("features/policy_trains_on_cpu.feature")


class StillEnv(gymnasium.Env[np.ndarray, np.int64]):
    def __init__(self) -> None:
        self.observation_space = spaces.Box(0.0, 1.0, (1,), np.float32)
        self.action_space = spaces.Discrete(2)

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[np.ndarray, dict[str, Any]]:
        return np.zeros(1, np.float32), {}

    def step(self, action: np.int64) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        return np.zeros(1, np.float32), 0.0, True, False, {}


@dataclass(slots=True)
class Training:
    models: list[PPO] = field(default_factory=lambda: [])
    threads: list[int] = field(default_factory=lambda: [])


@pytest.fixture
def torch_threads() -> Iterator[None]:
    # the trainer sets torch's threads for its whole process, which here is the test run's
    threads = torch.get_num_threads()
    yield
    torch.set_num_threads(threads)


@given("a machine whose torch sees no GPU", target_fixture="training")
def no_gpu(monkeypatch: pytest.MonkeyPatch, torch_threads: None) -> Training:
    training = Training()
    policy_model = trainer_module.policy_model

    def recorded(env: DummyVecEnv) -> PPO:
        model = policy_model(env)
        training.models.append(model)
        training.threads.append(torch.get_num_threads())
        return model

    def still_emulators(*args: object, **kwargs: object) -> DummyVecEnv:
        return DummyVecEnv([StillEnv])

    def started(output: Path) -> bool:
        return True

    def logging_kept(level: str) -> None:
        return None

    def stopped() -> bool:
        return False

    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    monkeypatch.setattr(trainer_module, "policy_model", recorded)
    monkeypatch.setattr(trainer_module, "SubprocVecEnv", still_emulators)
    monkeypatch.setattr(trainer_module, "wait_for_start", started)
    monkeypatch.setattr(trainer_module, "setup_logging", logging_kept)
    monkeypatch.setattr(trainer_module, "speedrun_alive", stopped)
    torch.set_num_threads(2)
    return training


@when("the policy starts training")
def starts(training: Training, tmp_path: Path) -> None:
    trainer_module.train_policy_forever(FakeWrapper, write_config(tmp_path))


@then("it trains on the CPU with one torch thread")
def on_cpu(training: Training) -> None:
    [model] = training.models
    assert model.device == torch.device("cpu")
    assert training.threads == [1]

import os
import signal
from pathlib import Path
from typing import Any

import gymnasium
import numpy as np
from gymnasium import spaces

from retrospeedlab.search.workflow.wrapper import WrapperClass

KILLED_MARK = "killed"
KILLED_AT_STEP = 8
EPISODE_STEPS = 16


# the first emulator to reach its eighth step is killed by the system, as the out-of-memory killer would
class KilledOnceEnv(gymnasium.Env[np.ndarray, np.int64]):
    def __init__(self, wrapper: WrapperClass, config: Path, output: Path, live: Path) -> None:
        self.mark = output / KILLED_MARK
        self.observation_space = spaces.Box(0.0, 1.0, (1,), np.float32)
        self.action_space = spaces.Discrete(2)
        self.steps = 0

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[np.ndarray, dict[str, Any]]:
        super().reset(seed=seed)
        return np.zeros(1, np.float32), {}

    def step(self, action: np.int64) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        self.steps += 1
        if self.steps == KILLED_AT_STEP and not self.mark.exists():
            self.mark.touch()
            os.kill(os.getpid(), signal.SIGKILL)
        return np.zeros(1, np.float32), 0.0, self.steps % EPISODE_STEPS == 0, False, {}

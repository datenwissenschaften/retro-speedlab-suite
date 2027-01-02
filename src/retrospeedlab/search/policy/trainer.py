import io
import math
import multiprocessing
import signal
import time
from collections.abc import Callable
from functools import partial
from multiprocessing.connection import wait
from multiprocessing.process import BaseProcess
from pathlib import Path
from types import FrameType
from typing import Any

import numpy as np
import torch
from loguru import logger
from numpy.typing import NDArray
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.logger import configure
from stable_baselines3.common.policies import ActorCriticPolicy
from stable_baselines3.common.vec_env import SubprocVecEnv, VecEnv
from torch import nn

from retrospeedlab.engine.atomic import READABLE, atomic_write
from retrospeedlab.search.events import POLICY_ROUNDS, Events, load_events, now, run_attributes
from retrospeedlab.search.logger import LOG_LEVEL, setup_logging
from retrospeedlab.search.policy.env import EXIT, PolicyEnv
from retrospeedlab.search.policy.prior import BIAS, POLICY_FILE, WEIGHT, Weights
from retrospeedlab.search.settings import SearchConfig, load_config
from retrospeedlab.search.speedrun.live import LIVE_DIR
from retrospeedlab.search.speedrun.paths import tas_dir
from retrospeedlab.search.speedrun.policy_start import POLICY_EXITS_FILE, POLICY_START_FILE, save_policy_exit
from retrospeedlab.search.speedrun.report import CATEGORY
from retrospeedlab.search.workflow.wrapper import WrapperClass

ROLLOUT_DECISIONS = 1024
HIDDEN = 256
MINIBATCH = 256
EPOCHS = 4
LEARNING_RATE = 3e-4
ENTROPY_WEIGHT = 0.01
# the small MLP trains as fast on one CPU thread as on a GPU, and more threads only compete with the emulators
TORCH_THREADS = 1
DEVICE = torch.device("cpu")
WAIT_SECONDS = 30.0
POLICY_LOG = "policy.log"
SPAWN = "spawn"
SIGNAL_EXIT = 128
DROP_SECONDS = 5.0
DROPPED = (EOFError, ConnectionResetError, BrokenPipeError)
ENTROPY_LOSS = "train/entropy_loss"
EXPLAINED_VARIANCE = "train/explained_variance"
LOSS = "train/loss"
HYPERPARAMETERS = {
    "rollout_decisions": ROLLOUT_DECISIONS,
    "hidden": HIDDEN,
    "minibatch": MINIBATCH,
    "epochs": EPOCHS,
    "learning_rate": LEARNING_RATE,
    "entropy_weight": ENTROPY_WEIGHT,
}


def linear(layer: nn.Module) -> nn.Linear:
    if not isinstance(layer, nn.Linear):
        raise TypeError(f"The policy head is a {type(layer).__name__}, not a linear layer")
    return layer


def policy_weights(policy: ActorCriticPolicy) -> Weights:
    hidden = [layer for layer in policy.mlp_extractor.policy_net if isinstance(layer, nn.Linear)]
    weights: Weights = {}
    for index, layer in enumerate([*hidden, linear(policy.action_net)]):
        weights[f"{WEIGHT}{index}"] = layer.weight.detach().cpu().numpy()
        weights[f"{BIAS}{index}"] = layer.bias.detach().cpu().numpy()
    return weights


def export_policy(policy: ActorCriticPolicy, path: Path) -> None:
    buffer = io.BytesIO()
    np.savez(buffer, allow_pickle=True, **policy_weights(policy))
    atomic_write(path, buffer.getvalue(), READABLE)


def policy_model(env: VecEnv) -> PPO:
    model = PPO(
        "MlpPolicy",
        env,
        n_steps=ROLLOUT_DECISIONS,
        batch_size=MINIBATCH,
        n_epochs=EPOCHS,
        learning_rate=LEARNING_RATE,
        ent_coef=ENTROPY_WEIGHT,
        policy_kwargs={"net_arch": {"pi": [HIDDEN, HIDDEN], "vf": [HIDDEN, HIDDEN]}, "activation_fn": nn.Tanh},
        device=DEVICE,
    )
    model.set_logger(configure(None, []))
    return model


def training_run(settings: SearchConfig) -> dict[str, Any]:
    hyperparameters = {
        "category": CATEGORY,
        "policy_emulators": settings.speedrun.policy_emulators,
        **HYPERPARAMETERS,
    }
    return {**run_attributes(settings), "hyperparameters": hyperparameters}


class RoundCallback(BaseCallback):
    def __init__(self, output: Path, run: dict[str, Any], events: Events) -> None:
        super().__init__()
        self.output = output
        self.run = run
        self.events = events
        self.rounds = 0
        self.rewards = 0.0
        self.episodes = 0
        self.exits = 0

    def _on_step(self) -> bool:
        rewards: NDArray[np.float32] = self.locals["rewards"]
        dones: NDArray[np.bool_] = self.locals["dones"]
        self.rewards += float(np.sum(rewards))
        self.episodes += int(np.sum(dones))
        for info in self.locals["infos"]:
            if EXIT in info:
                self.exits += 1
                self.keep_exit(*info[EXIT])
        return True

    def keep_exit(self, state: str, pressed: np.ndarray) -> None:
        if save_policy_exit(self.output / POLICY_EXITS_FILE, state, pressed):
            logger.info(f"The policy found a way out of {state}; the search replays it next")

    def _on_rollout_start(self) -> None:
        if self.episodes == 0:
            return
        policy = self.model.policy
        if not isinstance(policy, ActorCriticPolicy):
            raise TypeError(f"The policy is a {type(policy).__name__}, not an actor-critic policy")
        export_policy(policy, self.output / POLICY_FILE)
        self.rounds += 1
        reward = self.rewards / self.episodes
        metrics = {
            "reward": reward,
            "exits": self.exits,
            "episodes": self.episodes,
            "exit_rate": self.exits / self.episodes,
            **self.learning(),
        }
        self.publish(metrics)
        logger.info(
            f"Policy round {self.rounds}: reward {reward:.2f} per episode, {self.exits} exits in "
            f"{self.episodes} episodes"
        )
        self.rewards, self.episodes, self.exits = 0.0, 0, 0

    def learning(self) -> dict[str, float]:
        learned = self.logger.name_to_value
        if ENTROPY_LOSS not in learned or EXPLAINED_VARIANCE not in learned or LOSS not in learned:
            return {}
        return {
            "entropy": -learned[ENTROPY_LOSS],
            "explained_variance": learned[EXPLAINED_VARIANCE],
            "loss": learned[LOSS],
        }

    def publish(self, metrics: dict[str, float]) -> None:
        payload = {
            **self.run,
            "round": self.rounds,
            "steps": self.num_timesteps,
            **{name: value for name, value in metrics.items() if math.isfinite(value)},
            "at": now(),
        }
        self.events.publish(POLICY_ROUNDS, self.run["game"], payload)


def speedrun_alive() -> bool:
    speedrun = multiprocessing.parent_process()
    if speedrun is None:
        raise RuntimeError("The policy trains only in a process the speedrun started")
    return speedrun.is_alive()


def wait_for_start(output: Path) -> bool:
    while not (output / POLICY_START_FILE).is_file():
        if not speedrun_alive():
            return False
        time.sleep(WAIT_SECONDS)
    return True


def stopped(number: int, frame: FrameType | None) -> None:
    # the runner's group stop and the search's terminate both send SIGTERM; a second one would break the shutdown
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    raise SystemExit(SIGNAL_EXIT + number)


def train_policy_forever(wrapper: WrapperClass, config: Path) -> None:
    signal.signal(signal.SIGTERM, stopped)
    settings = load_config(config)
    setup_logging(LOG_LEVEL)
    output = tas_dir(settings)
    logger.add(output / POLICY_LOG)
    try:
        train_policy(wrapper, config, settings, output)
    except Exception:
        # multiprocessing only prints a crashed process's traceback, so the policy logs it where Bugsink sees it
        logger.exception("The policy raised and stops")
        raise


def train_policy(wrapper: WrapperClass, config: Path, settings: SearchConfig, output: Path) -> None:
    if not wait_for_start(output):
        return
    make = partial(PolicyEnv, wrapper, config, output, output / LIVE_DIR)
    torch.set_num_threads(TORCH_THREADS)
    env = emulators(make, settings.speedrun.policy_emulators)
    model = policy_model(env)
    callback = RoundCallback(output, training_run(settings), load_events(settings.events))
    while speedrun_alive():
        try:
            model.learn(ROLLOUT_DECISIONS * env.num_envs, callback=callback, reset_num_timesteps=False)  # pyright: ignore[reportUnknownMemberType]
        except DROPPED:
            killed = end_dropped(env)
            if not killed:
                raise
            logger.warning(f"The system ended policy emulators with {', '.join(killed)}; they start again")
            env = emulators(make, settings.speedrun.policy_emulators)
            model.set_env(env)  # pyright: ignore[reportUnknownMemberType]
    env.close()
    logger.warning("The speedrun has stopped, so the policy stops with it")


def emulators(make: Callable[[], PolicyEnv], count: int) -> SubprocVecEnv:
    return SubprocVecEnv([make] * count, start_method=SPAWN)


def end_dropped(env: SubprocVecEnv) -> list[str]:
    # an emulator the system killed leaves no traceback, only its signal; one that raised is a bug and stops the policy
    processes: list[BaseProcess] = env.processes  # pyright: ignore[reportUnknownMemberType]
    ended = wait([process.sentinel for process in processes], DROP_SECONDS)
    dropped = [process for process in processes if process.sentinel in ended]
    for process in processes:
        process.terminate()
        process.join()
    for remote in env.remotes:
        remote.close()
    codes = [process.exitcode for process in dropped]
    return [signal.Signals(-code).name for code in codes if code is not None and code < 0]

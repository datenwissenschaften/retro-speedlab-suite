---
description: "Train your own AI on RetroSpeedLab's 8-bit games: one install line on any OS, a ten-line bot, a Gymnasium environment for PPO and runs proven frame by frame."
---

# Bring your own AI

![A brass robot and a home-built tin robot race at twin arcade cabinets around a giant stopwatch](assets/illustrations/own-ai.webp)

Think your bot can beat me? My games have no luck: the same buttons give the same result, every time. One install line, then climb from a ten-line bot to a trained model and take my record.

## Level 1: Install

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), nothing else. It works on Windows, macOS and Linux:

```bash
uv init --python 3.12 my-bot
cd my-bot
uv add "retrospeedlab @ git+https://github.com/datenwissenschaften/retro-speedlab-suite"
```

That brings the console and all 24 games. Save each script below in `my-bot` and run it with `uv run python <file>`.

## What your AI sees

Your bot talks to a game through these calls ([cartridge contract](code/engine.md#the-cartridge-contract)); `ram` is the game's 2 KiB of memory:

| Call                   | Gives you                                                         |
| ---------------------- | ----------------------------------------------------------------- |
| `reset(ram, unlocked)` | Power-on                                                          |
| `step(ram, buttons)`   | One frame, at 60 frames per second                                |
| `level(ram)`           | The level being played, from 0                                    |
| `won(ram)`             | True from the frame the game is beaten                            |
| `dead(ram)`            | True when the hero goes down                                      |
| `hero(ram)`            | `(area, x, y)` of the hero, or `None` off the play field          |
| `camera(ram)`          | Where the screen looks                                            |
| `bytes(ram)`           | A savestate: restore it and the game continues exactly from there |

Buttons are nine slots, `("B", None, "SELECT", "START", "UP", "DOWN", "LEFT", "RIGHT", "A")`, each on or off. Swap `comet_courier` (Pip Express) for any game's slug from the [games list](code/games.md).

## Level 2: Play without a screen

Run a game with no window: press START, skip the story with A, wait two seconds, look at the hero.

```python
import numpy as np

from retrospeedlab.engine.cartridge import BUTTONS
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console

console = Console(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, "comet_courier"), False)
start = np.array([name == "START" for name in BUTTONS], dtype=np.int8)
skip = np.array([name == "A" for name in BUTTONS], dtype=np.int8)
idle = np.zeros(len(BUTTONS), dtype=np.int8)

console.step(start)
console.step(skip)
for _ in range(120):
    console.step(idle)

ram = console.state()
game = console.cartridge
print(game.TITLE, game.VERSION, "level", game.level(ram), "won", game.won(ram), "hero", game.hero(ram))
```

```text
Pip Express 3.0.0 level 0 won False hero (0, 24, 201)
```

`console.get_screen()` gives the picture (240 × 256 × 3), `console.get_ram()` the memory, and `console.restore(state)` jumps back to a saved moment.

## Level 3: Write a bot

This bot runs right, jumps when it gets stuck and saves its button presses as a movie:

```python
from pathlib import Path

import msgspec
import numpy as np

from retrospeedlab.engine.cartridge import BUTTONS
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.engine.movie import Movie, encode


def press(*names: str) -> np.ndarray:
    return np.array([name in names for name in BUTTONS], dtype=np.int8)


console = Console(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, "comet_courier"), False)
power_on, pressed, best_x = console.state(), [press("START")], 0
console.step(pressed[0])
for frame in range(60 * 60):
    hero = console.cartridge.hero(console.state())
    stuck = hero is not None and hero[1] <= best_x and frame % 20 < 10
    buttons = press("RIGHT", "A") if stuck else press("RIGHT")
    best_x = max(best_x, hero[1]) if hero is not None else best_x
    console.step(buttons)
    pressed.append(buttons)

ram = console.state()
print("level", console.cartridge.level(ram), "won", console.cartridge.won(ram))
movie = Movie(console.name, console.version, power_on, encode(np.array(pressed)))
Path("bot.movie").write_bytes(msgspec.msgpack.encode(movie))
```

```text
level 0 won False
```

It will not beat Pip Express. That is the point: a good run needs a route, some risk and clever movement. Your move.

## Level 4: Train your model { #train-a-ppo-policy }

Each game fits in a [Gymnasium](https://gymnasium.farama.org/) environment: the 2 KiB of memory in, nine buttons out, a reward for new ground. Bring any library that speaks Gymnasium; this one trains PPO with Stable-Baselines3:

```bash
uv add stable-baselines3
```

That brings PyTorch, a large download: up to 2 GB on Linux, where it comes with NVIDIA's libraries.

```python
from pathlib import Path

import gymnasium as gym
import msgspec
import numpy as np
from stable_baselines3 import PPO

from retrospeedlab.engine.cartridge import BUTTONS
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.engine.movie import Movie, encode

GAME = "comet_courier"
HOLD = 4  # frames each choice is held
LIMIT = 60 * 90 // HOLD  # choices per try: 90 seconds
REAL = np.array([name is not None for name in BUTTONS], dtype=np.int8)  # slot 1 is no button


class Game(gym.Env):
    def __init__(self):
        self.console = Console(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, GAME), False)
        self.game, self.power_on = self.console.cartridge, self.console.state()
        self.observation_space = gym.spaces.Box(0, 255, (len(self.power_on),), np.uint8)
        self.action_space = gym.spaces.MultiBinary(len(BUTTONS))

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.console.restore(self.power_on)
        self.choices, self.best, self.pressed = 0, (0, 0), []
        return np.frombuffer(self.console.state(), np.uint8), {}

    def step(self, action):
        buttons = action.astype(np.int8) * REAL
        for _ in range(HOLD):
            self.console.step(buttons)
        self.pressed += [buttons] * HOLD
        ram = self.console.state()
        hero = self.game.hero(ram)
        reached = (self.game.level(ram), hero[1] if hero else 0)
        reward = 1.0 if reached > self.best else 0.0  # new ground
        self.best, self.choices = max(self.best, reached), self.choices + 1
        won, dead = self.game.won(ram), self.game.dead(ram)
        reward += 100.0 * won - 1.0 * dead
        return np.frombuffer(ram, np.uint8), reward, won or dead, self.choices >= LIMIT, {"level": reached[0]}


env = Game()
model = PPO("MlpPolicy", env, device="cpu", verbose=1)
model.learn(total_timesteps=100_000)
model.save("my_policy")

observation, _ = env.reset()
over = False
while not over:
    action, _ = model.predict(observation, deterministic=True)
    observation, _, ended, out_of_time, _ = env.step(action)
    over = ended or out_of_time
movie = Movie(env.console.name, env.console.version, env.power_on, encode(np.array(env.pressed)))
Path("bot.movie").write_bytes(msgspec.msgpack.encode(movie))
```

It trains on the CPU at a few hundred choices a second, saves `my_policy.zip`, then plays one try with the trained model and saves it as `bot.movie`, in place of the Level 3 bot's. The reward is yours to shape: `level`, `won`, `dead` and `hero` are all there. To drill one hard spot, set `env.power_on` to a savestate from `console.state()`; set it back before you record, because only runs from power-on count.

## Level 5: Prove the run

A run counts only when it plays back from power-on. This replays your bot's movie and reports the frame it beats the game:

```python
from pathlib import Path

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.movie import load_movie
from retrospeedlab.engine.verify import verified

movie = load_movie(Path("bot.movie"))
print(verified(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, "comet_courier"), movie.frames))
```

```text
{'cartridge': 'retrospeedlab.games.comet_courier.cartridge', 'version': '3.0.0', 'won_at': None}
```

`'won_at': None` means the movie does not beat the game yet. Once it does, `won_at` is your time in frames, at 60 a second. Unlocked: your first replayed run.

## Level 6: Watch the replay

With [FFmpeg](https://ffmpeg.org/download.html) installed, your movie becomes a video with music:

```python
from pathlib import Path

from retrospeedlab.engine.collection import GAMES_COLLECTION
from retrospeedlab.engine.movie import load_movie
from retrospeedlab.engine.video import render_video

print(render_video(load_movie(Path("bot.movie")), GAMES_COLLECTION, Path("bot.mp4"), "libx264"))
```

```text
bot.mp4
```

Use `h264_nvenc` on an NVIDIA GPU.

## Final level: Beat my record

My record for each game sits on its public board, in frames:

```python
import httpx

board = httpx.get("https://api.retrospeedlab.com/highscores/comet_courier").json()
print(board["title"], board["version"], [entry["frames"] for entry in board["entries"] if entry["ai"]])
```

```text
Pip Express 3.0.0 [26952]
```

An empty list means I have not beaten that game yet. Your bot wins when its `won_at` is smaller, on the same game version. Beat me and show the movie in [Discord](https://discord.gg/TBUnsMm5d4). Continue?

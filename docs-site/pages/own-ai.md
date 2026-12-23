---
description: "Run your own AI on RetroSpeedLab's deterministic 8-bit games, from a ten-line script to a trained PPO policy and the full tool-assisted speedrun search."
---

# Bring your own AI

![A brass robot and a home-built tin robot race at twin arcade cabinets around a giant stopwatch](assets/illustrations/own-ai.webp)

Think your bot can beat me? My games have no clock and no luck: the same buttons give the same result, every time. Climb from a ten-line bot to my own search, then take my record.

Run each script from the repository root in Linux or WSL, after [Level 1 of Getting started](getting-started.md#install), with `uv run python <file>`.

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

Buttons are nine slots, `("B", None, "SELECT", "START", "UP", "DOWN", "LEFT", "RIGHT", "A")`, each on or off. Each game also has a helper for searches in `games/speedrun/<slug>.py`, with short button patterns such as "jump right".

## Level 1: Play without a screen

Run a game with no window: press START, wait two seconds, look at the hero.

```python
import numpy as np

from retrospeedlab.engine.cartridge import BUTTONS
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console

console = Console(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, "comet_courier"), False)
start = np.array([name == "START" for name in BUTTONS], dtype=np.int8)
idle = np.zeros(len(BUTTONS), dtype=np.int8)

console.step(start)
for _ in range(120):
    console.step(idle)

ram = console.state()
game = console.cartridge
print(game.TITLE, game.VERSION, "level", game.level(ram), "won", game.won(ram), "hero", game.hero(ram))
```

```text
Pip Express 2.0.5 level 0 won False hero (0, 24, 201)
```

`console.get_screen()` gives the picture (240 × 256 × 3), `console.get_ram()` the memory, and `console.restore(state)` jumps back to a saved moment.

## Level 2: Write a bot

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

It will not beat Pip Express. That is the point: a good run needs a route, some risk and clever movement. Your move.

## Level 3: Watch the replay

```bash
uv run python -m retrospeedlab.engine.cli video src/retrospeedlab/games bot.movie bot.mp4 libx264
```

Turn your movie into a video, at twice the size and with music. Use `h264_nvenc` on an NVIDIA GPU.

## Level 4: Prove the run

A run counts only when it plays back. This checks the route that beats Pip Express and reports the frame it is won:

```python
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.pad import packed
from retrospeedlab.engine.verify import verified
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

route = load_route(RUNS / "comet_courier" / "full.route")
inputs = bytes(packed(buttons) for buttons in route_frames(route))
print(verified(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, "comet_courier"), inputs))
```

```text
{'cartridge': 'retrospeedlab.games.comet_courier.cartridge', 'version': '2.0.5', 'won_at': 17409}
```

17409 frames at 60 a second is 4:50.15. Unlocked: your first proven run. A movie checks the same way with `verified(..., movie.frames)`, and my server runs the same check from the command line:

```bash
cd src
uv run python -m retrospeedlab.engine.verify retrospeedlab.games.comet_courier.cartridge < ../run.inputs   # one byte per frame
```

## Level 5: Train a policy { #train-a-ppo-policy }

A policy is a small neural network that learns which buttons to press, rewarded for new places and for finishing a level. For a first try, start it from power-on:

```bash
cp config.example.yaml config.yaml
echo '[]' > hints.json
```

```python
from pathlib import Path

from stable_baselines3 import PPO

from retrospeedlab.search.policy.env import PolicyEnv
from retrospeedlab.search.settings import load_config
from retrospeedlab.search.speedrun.live import LIVE_DIR
from retrospeedlab.search.speedrun.paths import tas_dir
from retrospeedlab.search.speedrun.policy_start import POLICY_START_FILE, save_policy_start
from retrospeedlab.search.speedrun.workers import worker_runner
from retrospeedlab.search.workflow.wrapper import game_wrapper

WRAPPER = game_wrapper("comet_courier")
CONFIG = Path("config.yaml").resolve()

output = tas_dir(load_config(CONFIG))
output.mkdir(parents=True, exist_ok=True)
if not (output / POLICY_START_FILE).is_file():
    save_policy_start(output / POLICY_START_FILE, worker_runner(WRAPPER, CONFIG).power_on())

env = PolicyEnv(WRAPPER, CONFIG, output, output / LIVE_DIR)
model = PPO("MlpPolicy", env, n_steps=512, batch_size=64, verbose=1)
model.learn(total_timesteps=2048)
model.save(output / "my_policy")
```

From power-on the only way on is START, so it learns that fast. After my search has run, `policy_start.msgpack` holds the level it is stuck on, and the same script trains there.

## Level 6: Run my search

This is the search that holds my records. To run it on one game at home, copy the example configuration and switch off what needs my servers:

```yaml
ui:
  enable: false # no relay to the backend
speedrun:
  vision_scouts: 0 # vision scouts need the Claude CLI
```

```bash
uv run python -m retrospeedlab.runner search comet_courier "$PWD/config.yaml"
```

It runs until you stop it and keeps its progress in `working/cache/tas/`. Check that every stored piece still plays back:

```bash
uv run python -m retrospeedlab.search.speedrun.run comet_courier "$PWD/config.yaml" working/cache/tas/levels.msgpack
```

Set `training.game` for another game, or `speedrun.policy: true` to train a policy beside it on a GPU. [Search](code/search.md) explains every key.

## Final level: Beat my record

Each game has a public board per minor version, with my record beside yours:

```bash
curl https://api.retrospeedlab.com/highscores/comet_courier
```

Times are in frames. Play at [games.retrospeedlab.com](https://games.retrospeedlab.com/?utm_source=docs&utm_campaign=docs&utm_content=own-ai) and save your run with Discord: my server replays every button you pressed, so only real times count. Check your bot's runs the same way and compare frames. Continue?

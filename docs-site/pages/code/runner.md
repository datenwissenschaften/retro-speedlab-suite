---
description: "The RetroSpeedLab runner rotates the speedrun search over every game on the GPU server, splits the turns with a bandit and starts the lab by hand."
---

# Runner

![A brass robot shovels coal into a furnace that turns a carousel of cartridges, one lit by a spotlight and filmed by a camera](../assets/illustrations/code-runner.webp)

The runner keeps the boiler lit. It gives each game its turn at the search, puts one on stream, and can call in the lab when a game is stuck.

## How it works

- Games take turns by the clock, two hours each.
- One game per turn is on stream; the others search off camera.
- It learns which way of searching saves the most time and gives that one more workers.
- The lab is an AI coding session on a stuck game. Its changes ship only if every check passes and the run still replays.

## For engineers

`src/retrospeedlab/runner/` runs the [search](search.md) for every game, turn after turn, on the GPU server, and starts the lab.

```bash
uv run python -m retrospeedlab.runner rotate src/retrospeedlab/runner/config.yaml
uv run python -m retrospeedlab.runner search <slug> <config>
uv run python -m retrospeedlab.runner power-on src/retrospeedlab/runner/config.yaml
uv run python -m retrospeedlab.runner lab src/retrospeedlab/runner/config.yaml
uv run python -m retrospeedlab.runner lab-game src/retrospeedlab/runner/config.yaml comet_courier
```

| Command    | What it does                                                                              |
| ---------- | ----------------------------------------------------------------------------------------- |
| `rotate`   | Takes turns forever; the runner app's main process                                        |
| `search`   | Searches one game until stopped                                                           |
| `power-on` | Powers on every game and plays 300 frames of its action table; a failure stops the deploy |
| `lab`      | Starts a lab session on the most stagnant game                                            |
| `lab-game` | Starts a lab session on the game you name                                                 |

### The rotation

Turn _t_ is the current `turn_minutes` block of the clock. The cycle is every game in collection order plus a **Best runs** position, which replays verified records; a turn's lineup is the `slots` entries from position _t_. Slot 1 is on stream unless the backend features another game of the turn, and the first `policy_slots` slots also train the PPO policy. The rotation needs no GPU: the PPO policy trains on one CPU thread and the videos are encoded with `libx264`.

With `bandit.enabled`, a Thompson-sampling bandit in the [lake](lake.md#experiments) splits each turn's workers by the kinds that save the most frames; a `holdout` share of game-turns keeps the static split.

### The lab

`lab` picks the game with no record, or the longest without progress for at least `stagnant_hours`, and `lab-game` takes the one you name. Then the runner:

1. runs a Claude Code session on a fresh clone, as an unprivileged user, for `minutes`;
2. rejects the run if it changes anything outside `src/retrospeedlab/games/` and `tests/games/`;
3. rebases it on `main`, runs every check in `lab.checks` and replays the movie from power-on;
4. if all pass, opens a pull request `lab/<slug>-<stamp>` that merges once CI passes.

The session never sees `GITHUB_TOKEN`; the runner pushes for it.

### Configuration

`runner/config.yaml` holds the rotation (`turn_minutes`, `slots`, `policy_slots`, `search_restarts`), the search settings each game starts from, the bandit (`enabled`, `holdout`) and the lab (`model`, `minutes`, `wrap_up_minutes`, `check_minutes`, `stagnant_hours`, `checks`, `git_name`, `git_email`), plus `collection` and `working`. The image is `deploy/runner/Dockerfile`.

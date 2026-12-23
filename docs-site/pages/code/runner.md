---
description: "The RetroSpeedLab runner rotates the speedrun search over every game on the GPU server, splits the turns with a bandit and starts the lab by hand."
---

# Runner

The runner keeps the boiler lit. It gives each game its turn at the search, puts one on stream, and can call in the lab when a game is stuck.

## How it works

- Games take turns by the clock, two hours each.
- One game per turn is on stream; the others search off camera.
- It learns which way of searching saves the most time and gives that one more workers.
- The lab is an AI coding session on a stuck game. Its changes ship only if every check passes and the run still replays.
- The search is often paused to save power.

## For engineers

`src/retrospeedlab/runner/` runs the [search](search.md) for every game, turn after turn, on the GPU server, and starts the lab.

The GPU server is often off and the search paused to save power; the maintainer never wakes it and says in its digest when the search looks ready. Back on, the search resumes, and the autodeploy copies the runner's signal files (search logs, routes, records, lab reports) to the lake and the maintainer.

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

Turns follow the clock: with `turn_minutes: 120`, turn _t_ is the current two-hour block. The cycle is every game in collection order plus a **Best runs** position; a turn's lineup is the `slots` entries from position _t_.

- **Slot 1 is on stream**, unless the backend features another game of the turn. Best runs in slot 1 replays verified records while the rest search off stream.
- **The first `policy_slots` slots** also train the PPO policy on the GPU.
- **One search process per game**, restarted up to `search_restarts` times. A game that keeps crashing alerts and waits for its next turn.
- **The coming turns** go to the backend, so the stream shows what is next.

The rotation needs `h264_nvenc` and refuses to start without an NVIDIA GPU.

### The search bandit

With `bandit.enabled`, each turn asks the backend for the worker shares the lake computed: a Thompson-sampling bandit learns which kind (scouts, backtrackers, beam scouts, vision scouts, polishers) saves the most frames per worker-second. The runner splits its workers by share; a kind with workers in the static split keeps at least one. A deterministic hash puts `holdout` (20 %) of game-turns on the static split so the lake can measure the bandit. Each turn's arm and workers go to Kafka as `runs.allocations`.

### The lab

The lab runs only by hand: `lab <config>` or `lab-game <config> <slug>`. `lab` picks the most stagnant game: no record first, then longest without progress while on turn, at least `stagnant_hours`. It then:

1. clones the public repository and runs a Claude Code session as the unprivileged `agent` user on the game's package for `minutes`, with scout, researcher, engineer and verifier subagents, plus a wrap-up round if the first runs out of time;
2. rejects the run if it changes anything outside `src/retrospeedlab/games/` and `tests/games/`;
3. rebases them on `main`, runs every check in `lab.checks` and replays the movie from power-on;
4. if all pass, pushes `lab/<slug>-<stamp>` and opens a pull request with the report that squash-merges once CI passes, then searches the game's barred states again.

The session can never push. The runner fetches its commits as a bundle and pushes with `GITHUB_TOKEN`, which the agent never sees. The outcome (notes only, rejected or deployed), reports and timeline go to the backend; `lab.events` on Kafka marks the start, judging and finish with the outcome.

### Configuration

`runner/config.yaml` holds the rotation (`turn_minutes`, `slots`, `policy_slots`, `search_restarts`), the search settings each game's configuration starts from, the bandit (`enabled`, `holdout`) and the lab (`model`, `minutes`, `wrap_up_minutes`, `check_minutes`, `stagnant_hours`, `checks`, `git_name`, `git_email`), plus `collection` and `working`. The image is `deploy/runner/Dockerfile`.

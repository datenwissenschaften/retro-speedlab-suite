---
description: "The RetroSpeedLab runner rotates the speedrun search over every game on Kamado, the GPU server, splits the turns with a bandit and starts the lab."
---

# Runner

`src/retrospeedlab/runner/` runs the [search](search.md) for every game of the collection, one turn after another, on Kamado, the GPU server. It also starts the lab. Kamado is switched off and the search paused for now to save power; the maintainer never wakes it and only says in its digest when the search looks ready to resume. Once Kamado is on again the search picks up where it stopped, and the autodeploy on Kura copies the runner's small signal files (search logs, routes, records, lab reports) to Kura for the lakehouse and the maintainer while it runs.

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

## The rotation

Turns follow the clock: with `turn_minutes: 120`, turn _t_ is the current two-hour block. The cycle is every game in collection order plus one **Best runs** position, and the turn's lineup is the `slots` entries starting at position _t_.

- **Slot 1 is on stream**, unless the backend features another game of the turn. When Best runs is in slot 1, the stream replays verified records while the other games search off stream.
- **The first `policy_slots` slots train the PPO policy** on the GPU beside their search.
- Each turn writes every game's configuration, starts one search process per game and restarts one that stops, up to `search_restarts` times. A game that keeps crashing raises an alert and waits for its next turn.
- The schedule of the coming turns goes to the backend, so the stream can show what is next.

The rotation needs the `h264_nvenc` encoder, so it refuses to start without an NVIDIA GPU.

## The search bandit

With `bandit.enabled`, each game's turn asks the lake for its worker shares: a Thompson-sampling bandit over the worker kinds (scouts, backtrackers, beam scouts, vision scouts, polishers) learns which kind saves the most frames per worker-second. The runner splits its worker total by those shares and keeps at least one worker of every kind. A deterministic hash puts `holdout` (20 %) of the game-turns on the static split, so the lake can measure whether the bandit helps. Each turn's arm and workers go to Kafka as `runs.allocations`.

## The lab

The lab no longer runs on a schedule: the times are decent, and RetroSpeedLab is past its MVP. The owner can still start it by hand with `python -m retrospeedlab.runner lab <config>` or `lab-game <config> <slug>`. The lab job picks the most stagnant game: games without a record first, then the one that has gone longest without progress while on turn, at least `stagnant_hours`. It then:

1. clones the public repository as the unprivileged `agent` user and runs a Claude Code session, also as `agent`, on the game's package for `minutes`, with a team of scout, researcher, engineer and verifier subagents and a wrap-up at the end;
2. keeps only commits that touch `src/retrospeedlab/games/` and `tests/games/`;
3. rebases them on `main`, runs every check in `lab.checks` and replays the movie from power-on;
4. only when all of that passes, pushes them to a branch `lab/<slug>-<stamp>` and opens a pull request with the run's report that auto-merges (squash) once CI passes, then searches the game's barred states again.

The session itself can never push: the runner fetches the session's commits as a bundle and pushes from its own repository with `GITHUB_TOKEN`, a fine-grained token for the suite (Contents and Pull requests: read and write) that the agent never sees. Its outcome (notes only, rejected or deployed), its reports and its timeline go to the backend and to Kafka as `lab.events`.

## Configuration

`runner/config.yaml` holds the rotation (`turn_minutes`, `slots`, `policy_slots`, `search_restarts`), the search settings each game's configuration is built from, the bandit (`enabled`, `holdout`) and the lab (`model`, `minutes`, `wrap_up_minutes`, `check_minutes`, `stagnant_hours`, `checks`). The runner image is `deploy/runner/Dockerfile`.

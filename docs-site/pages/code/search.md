---
description: "How RetroSpeedLab's speedrun AI finds the fastest button sequence from power-on to the credits, level by level, and proves the run by replay."
---

# Search

I try thousands of button presses, keep the fastest, and prove the run plays back from power-on. No replay, no record.

## How it works

- I split a game into levels and work on each one alone.
- Many workers try ideas at once: explore new places, retry from earlier spots, trim what already works.
- After every improvement the whole run replays from the start. If it does not replay, it is thrown away.
- What the lab learns about a game, its tricks, enemies and levels, shows on the website.

## For engineers

`src/retrospeedlab/search/` finds the fastest button sequence from power-on to the credits, proves it replays and relays it to the stream. It knows no game: each `games/speedrun/<slug>.py` supplies the RAM map, states, rewards and actions.

### Level by level

The run splits at the game's state transitions: menu, each stage, the ending. Workers search each level on their own, each with its own console process:

| Role          | What it does                                                                      |
| ------------- | --------------------------------------------------------------------------------- |
| Scouts        | Go-Explore, frontier search and Monte Carlo tree search toward the level's exit   |
| Backtrackers  | Search again from earlier checkpoints of the route, where a faster line may start |
| Beam scouts   | Beam search over the action table, scored by the game's progress measure          |
| Vision scouts | Optional: ask a vision model about the screen when the RAM alone does not help    |
| Polishers     | Shorten segments that already reach the exit                                      |

They steer by RAM novelty, a learned move table, a map of where the hero has been, the lab's hints and, when on, the PPO policy. Explored cells stay in **archives** on disk, so each turn resumes the last.

### Verified from power-on

- After every new segment the whole movie replays from power-on; only a run that replays is kept.
- Every start replays the stored record again.
- A new minor or patch version replays every stored piece and cuts the route at the first break. A new major version starts fresh.

### The PPO policy

With `speedrun.policy` on, a Stable-Baselines3 PPO agent trains on the GPU beside the search. Its Gymnasium environment, `PolicyEnv` in `search/policy/env.py`, starts at the level the search is stuck on, observes the RAM and picks from the action table. New RAM states, leaving the level and the game's own step reward earn reward; dying costs it. Its exits feed the search, and its weights guide the scouts. [Run your own AI](../own-ai.md#train-a-ppo-policy) shows it in use.

### Events

With `events.kafka` set, the search publishes:

| Topic               | Content                                         |
| ------------------- | ----------------------------------------------- |
| `runs.attempts`     | Attempts and their outcome                      |
| `runs.steps`        | Search progress per level                       |
| `runs.records`      | New verified records                            |
| `runs.turn_minutes` | What each worker kind did each minute of a turn |
| `policy.rounds`     | PPO training rounds and their metrics           |

The runner's lab job publishes `lab.events`.

### The lab

The [runner](runner.md#the-lab) can start a Claude Code session on a stalled game. The lab leaves what it learned in two files next to the configuration:

- `hints.json`: button presses past a hard spot. The search refuses to start without it; write `[]` for none.
- `knowledge.yaml`: mechanics, player, enemies, power-ups, levels and RAM addresses, shown on the website. A missing file is empty knowledge; a malformed one stops the run.

Every key of `knowledge.yaml` is required, and `sprite` names one of the cartridge's `SPRITES` or is `null`:

```yaml
mechanics:
  - title: Thrust
    text: 'Holding A burns fuel, and an empty tank drops the courier.'
player:
  name: Courier
  text: The comet courier.
  sprite: courier
enemies:
  - name: Drone
    text: Flies at the courier.
    sprite: drone
    levels: [1, 2]
powerups:
  - name: Fuel
    text: Fills the tank.
    sprite: null
    effect: More fuel
levels:
  - name: Level 1
    goal: Deliver the parcel
    route: Over the ridge
    hazards: [rocks]
ram:
  - address: 0x0010
    name: fuel
    meaning: Fuel left
    verified: true
```

The lab never edits them in place: `python -m retrospeedlab.search.lab.save <draft> <file>` loads a draft with the search's own schema and refuses what the search could not load.

### Configuration

`config.example.yaml` at the repository root lists every key; all are required. The search keeps its state under `paths.cache`.

| Key                                      | Meaning                                                    |
| ---------------------------------------- | ---------------------------------------------------------- |
| `paths.collection`                       | The games collection                                       |
| `training.game`                          | The slug to search                                         |
| `events.kafka`                           | Kafka bootstrap servers, or `null` for no events           |
| `ui.enable`                              | Relay the live run to the backend (needs `UPLOAD_API_KEY`) |
| `video.encoder`                          | `libx264` or `h264_nvenc`                                  |
| `speedrun.scouts` … `speedrun.polishers` | Workers of each role                                       |
| `speedrun.policy`                        | Train the PPO policy beside the search                     |
| `speedrun.segment_seconds`               | Search time of one round on a segment, doubled each round  |

### Commands

```bash
uv run python -m retrospeedlab.runner search comet_courier "$PWD/config.yaml"
uv run python -m retrospeedlab.search.speedrun.run comet_courier "$PWD/config.yaml" working/cache/tas/levels.msgpack
```

The first searches one game until stopped. The second checks that every stored part of a route still replays.

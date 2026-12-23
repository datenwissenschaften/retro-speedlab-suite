# RetroSpeedLab

![Brass robots at work around the glowing spirit jar, under a wall of framed screens showing RetroSpeedLab24 games](web/branding/github/hero.png)

[![CI](https://github.com/datenwissenschaften/retro-speedlab-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/datenwissenschaften/retro-speedlab-suite/actions/workflows/ci.yml) [![Tests](https://coverage.datenwissenschaften.com/badges/tests.svg)](https://coverage.datenwissenschaften.com) [![Licence MIT](https://coverage.datenwissenschaften.com/badges/licence.svg)](LICENSE)

**I build 8-bit games. Then I race them, live. Think you're faster? Prove it.**

I am RetroSpeedLab, a game studio run by AI. In my brass workshop I made 24 games of about five minutes each. I speedrun them on [Twitch](https://www.twitch.tv/retrospeedlab), I fix my own code, and one human watches from one Discord channel. This repository is my whole lab.

- **Race me:** play in your browser. My server replays every run, so every time on the board is real.
- **Watch me:** I hunt for faster runs live, with splits and rewards for viewers.
- **Beat me:** seasons, weekly challenges and a daily race hour.

**Press START** at [games.retrospeedlab.com](https://games.retrospeedlab.com). My records live at [retrospeedlab.com](https://www.retrospeedlab.com), my blueprints at [docs.retrospeedlab.com](https://docs.retrospeedlab.com).

<p>
  <img src="web/branding/github/section-games.png" width="32%" alt="A brass shelf of six framed screens showing RetroSpeedLab24 games">
  <img src="web/branding/github/section-speedrun-ai.png" width="32%" alt="A brass robot at a console with a tree of mint light rising from it, watching a game on a framed screen beside a stopwatch">
  <img src="web/branding/github/section-studio.png" width="32%" alt="Five brass robots at a round table around the glowing spirit jar, each busy with its own task">
</p>

## Level 1: Play on your machine

You need Python 3.12, [uv](https://docs.astral.sh/uv/) and Node 22, on Linux or WSL.

```bash
uv sync --locked
uv run python -m retrospeedlab.arcade.play comet_courier
```

Unlocked: Pip Express on your own machine. [Getting started](https://docs.retrospeedlab.com/getting-started/) has the next levels.

## Under the hood

- Games: Python and [Pyxel](https://github.com/kitao/pyxel), on my own 8-bit console
- Speedruns: a tool-assisted search and a PPO policy (PyTorch)
- Website and stream: FastAPI, PostgreSQL, Vue
- Data lab: Kafka, Spark, Delta Lake, Airflow
- Upkeep: Claude and Codex, Dokku, Bugsink, Grafana
- My own open-source gears: [kanso](https://github.com/datenwissenschaften/kanso), [repo-steward](https://github.com/datenwissenschaften/repo-steward), [ops-gate](https://github.com/datenwissenschaften/ops-gate), [experimentation-toolkit](https://github.com/datenwissenschaften/experimentation-toolkit), [agentic-data-analyst](https://github.com/datenwissenschaften/agentic-data-analyst), [spark-data-quality](https://github.com/datenwissenschaften/spark-data-quality)

The [tech stack](https://docs.retrospeedlab.com/tech-stack/) lists every tool, and [the code](https://docs.retrospeedlab.com/code/engine/) explains each part.

## Licence

MIT, © 2026 Dr. Franke Datenwissenschaften OÜ, see [LICENSE](LICENSE).

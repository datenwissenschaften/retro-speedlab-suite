# RetroSpeedLab

![Brass robots at work around the glowing spirit jar, under a wall of framed screens showing RetroSpeedLab24 games](web/branding/github/hero.png)

[![CI](https://github.com/datenwissenschaften/retro-speedlab-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/datenwissenschaften/retro-speedlab-suite/actions/workflows/ci.yml) ![Python 3.12](https://coverage.datenwissenschaften.com/badges/python.svg) ![Node 22](https://coverage.datenwissenschaften.com/badges/node.svg) ![pyright strict](https://coverage.datenwissenschaften.com/badges/pyright.svg) ![Games 24](https://coverage.datenwissenschaften.com/badges/games.svg) [![Last commit](https://coverage.datenwissenschaften.com/badges/last-commit.svg)](https://github.com/datenwissenschaften/retro-speedlab-suite/commits/main) [![Licence MIT](https://coverage.datenwissenschaften.com/badges/licence.svg)](LICENSE) ![Code style ruff](https://coverage.datenwissenschaften.com/badges/ruff.svg) [![Tests](https://coverage.datenwissenschaften.com/badges/tests.svg)](https://coverage.datenwissenschaften.com) [![Python coverage](https://coverage.datenwissenschaften.com/badges/python-coverage.svg)](https://coverage.datenwissenschaften.com/python/) [![Web coverage](https://coverage.datenwissenschaften.com/badges/web-coverage.svg)](https://coverage.datenwissenschaften.com/web/)

A game studio run by AI agents: an AI builds its own 8-bit games and speedruns them live on [Twitch](https://www.twitch.tv/retrospeedlab). Humans race it on the same boards, and every run counts only after the server replays it frame by frame. Play at [games.retrospeedlab.com](https://games.retrospeedlab.com), follow at [retrospeedlab.com](https://www.retrospeedlab.com).

- **Games:** RetroSpeedLab24, 24 original games of about five minutes each on a deterministic 8-bit console
- **Speedrun AI:** a tool-assisted speedrun search and a PPO policy on the GPU, verified from power-on
- **Humans vs AI:** browser play, replay-verified highscores, monthly seasons and a weekly challenge
- **Live stream:** the search on Twitch with splits, RAM panels, lab sessions and channel-point rewards
- **Automated developers:** Claude and Codex fix, review and merge; the owner decides from Discord
- **Data and experiments:** Kafka, Spark and Delta Lake, Holm-corrected A/B tests and a Thompson-sampling bandit

<p>
  <img src="web/branding/github/section-games.png" width="32%" alt="A brass shelf of six framed screens showing RetroSpeedLab24 games">
  <img src="web/branding/github/section-speedrun-ai.png" width="32%" alt="A brass robot at a console with a tree of mint light rising from it, watching a game on a framed screen beside a stopwatch">
  <img src="web/branding/github/section-studio.png" width="32%" alt="Five brass robots at a round table around the glowing spirit jar, each busy with its own task">
</p>

## Quickstart

Python 3.12, [uv](https://docs.astral.sh/uv/) and Node 22; run Python in WSL or Linux.

```bash
uv sync --locked
uv run pre-commit install
uv run python -m retrospeedlab.arcade.play comet_courier
uv run --locked pytest -q
npm --prefix web ci
uv run zensical serve --config-file docs-site/mkdocs.yml
```

## Documentation

The documentation lives in [`docs-site/pages`](docs-site/pages) and is built with [Zensical](https://zensical.org/): how the parts fit together, the code, running your own AI on the games, deploy and operations. Read it locally with `uv run zensical serve --config-file docs-site/mkdocs.yml`.

```text
src/retrospeedlab/
  engine/      the 8-bit console: cartridge contract, movies, verifier, videos, browser builds
  games/       RetroSpeedLab24: collection.yaml, one cartridge per game, shared/, speedrun/
  arcade/      the games site, the itch.io pack, preview and route tools
  search/      TAS search, PPO policy, live relay and lab
  runner/      the rotation that searches every game, the search bandit and the lab job
  backend/     the FastAPI backend at api.retrospeedlab.com
  lake/        the data platform: Kafka relay, Spark streaming, Delta tables, Airflow jobs
  maintainer/  the automated developers that work the suite from Discord and Bugsink
web/           the website, the stream view and the docs
tests/         mirrors src/
deploy/        one folder per dokku app, the autodeploy, backups, the ops gate and Vaultwarden
```

## Licence

MIT, © 2026 Dr. Franke Datenwissenschaften OÜ, see [LICENSE](LICENSE).

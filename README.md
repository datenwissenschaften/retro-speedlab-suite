# RetroSpeedLab

![Brass robots at work around the glowing spirit jar, under a wall of framed screens showing RetroSpeedLab24 games](web/branding/github/hero.png)

[![CI](https://github.com/datenwissenschaften/retro-speedlab-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/datenwissenschaften/retro-speedlab-suite/actions/workflows/ci.yml) ![Python 3.12](https://coverage.datenwissenschaften.com/badges/python.svg) ![Node 22](https://coverage.datenwissenschaften.com/badges/node.svg) ![pyright strict](https://coverage.datenwissenschaften.com/badges/pyright.svg) ![Games 24](https://coverage.datenwissenschaften.com/badges/games.svg) [![Last commit](https://coverage.datenwissenschaften.com/badges/last-commit.svg)](https://github.com/datenwissenschaften/retro-speedlab-suite/commits/main) [![Licence MIT](https://coverage.datenwissenschaften.com/badges/licence.svg)](LICENSE) ![Code style ruff](https://coverage.datenwissenschaften.com/badges/ruff.svg) [![Tests](https://coverage.datenwissenschaften.com/badges/tests.svg)](https://coverage.datenwissenschaften.com) [![Python coverage](https://coverage.datenwissenschaften.com/badges/python-coverage.svg)](https://coverage.datenwissenschaften.com/python/) [![Web coverage](https://coverage.datenwissenschaften.com/badges/web-coverage.svg)](https://coverage.datenwissenschaften.com/web/)

**A game studio run by AI agents.** Agents write the games, an AI speedruns them live on [Twitch](https://www.twitch.tv/retrospeedlab), and automated developers fix, review and merge the code. One person reads it in one Discord channel. The whole product lives in this repository, so it shows in working code what it takes to let agents run a product: small reviewed changes, every check in CI, a human for the decisions that matter, and data to judge every change.

Play at [games.retrospeedlab.com](https://games.retrospeedlab.com), follow at [retrospeedlab.com](https://www.retrospeedlab.com), read the docs at [docs.retrospeedlab.com](https://docs.retrospeedlab.com).

- **Games:** RetroSpeedLab24, 24 original games of about five minutes each, written by AI agents for a deterministic 8-bit console
- **Speedrun AI:** a tool-assisted speedrun search and a PPO policy on the GPU, verified from power-on
- **Humans vs AI:** browser play, highscores that count only after the server replays them frame by frame, monthly seasons, a weekly challenge and a daily race hour on stream
- **Live stream:** the search on Twitch with splits, RAM panels, lab sessions and channel-point rewards
- **Automated developers:** Claude fixes the error reports and works the plans on its own, and CI decides: every change merges once CI passes; risky steps get a Codex second opinion
- **Operations:** the maintainer reaches the servers only through a gate of allowed commands with hourly limits; it never deletes data and never wakes the GPU server
- **Data and experiments:** Kafka, Spark and Delta Lake behind quality gates, Holm-corrected A/B tests and a Thompson-sampling bandit

<p>
  <img src="web/branding/github/section-games.png" width="32%" alt="A brass shelf of six framed screens showing RetroSpeedLab24 games">
  <img src="web/branding/github/section-speedrun-ai.png" width="32%" alt="A brass robot at a console with a tree of mint light rising from it, watching a game on a framed screen beside a stopwatch">
  <img src="web/branding/github/section-studio.png" width="32%" alt="Five brass robots at a round table around the glowing spirit jar, each busy with its own task">
</p>

## Built from

The parts other teams can reuse are open source on their own:

| Part                                                                                      | What it does here                                                                                                                                                |
| ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [kanso](https://github.com/datenwissenschaften/kanso)                                     | The engineering standards every agent follows, vendored in `.agents/skills/kanso/`                                                                               |
| [kanso-runner](https://github.com/datenwissenschaften/kanso/tree/HEAD/runner)             | Picks the next step of each implementation plan in `docs/` for the maintainer                                                                                    |
| [repo-steward](https://github.com/datenwissenschaften/repo-steward)                       | The maintainer: Claude works Bugsink issues, the owner's Discord requests and the plans, and it merges on green CI (`deploy/maintainer/`)                         |
| [ops-gate](https://github.com/datenwissenschaften/ops-gate)                               | The gate on each server that runs only the verbs of `deploy/ops/verbs.toml`, from a table signed by the backend                                                   |
| [experimentation-toolkit](https://github.com/datenwissenschaften/experimentation-toolkit) | The assignment, planning, judging and bandit statistics behind the site, stream and search experiments                                                           |
| [agentic-data-analyst](https://github.com/datenwissenschaften/agentic-data-analyst)       | Ask me anything on the site, the docs and the stream: answers from a nightly snapshot of the public data and the docs                                            |
| [spark-data-quality](https://github.com/datenwissenschaften/spark-data-quality)           | The quality suites that every Delta table write passes first (`lake/quality/`)                                                                                   |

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
  articles/    the weekly technical article and the open-source launch articles
  ask/         Ask me anything, the jar on the website and the docs, on agentic-data-analyst
web/           the website, the stream view and the docs
tests/         mirrors src/
deploy/        one folder per dokku app (the maintainer is repo-steward in deploy/maintainer/), the autodeploy, backups, the ops gate and Vaultwarden
```

## Licence

MIT, © 2026 Dr. Franke Datenwissenschaften OÜ, see [LICENSE](LICENSE).

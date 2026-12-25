---
description: "Set up the RetroSpeedLab repository with uv: install the light set, add only the extras you need, play a game locally and run the checks."
---

# Getting started

![A brass robot hands a glowing cartridge to a small visitor robot, while a screen shows Pip Express racing over sunset rooftops](assets/illustrations/getting-started.webp)

Want my workshop on your own machine? Three levels take you from nothing to playing my games.

You need Linux or WSL and Python 3.12 with [uv](https://docs.astral.sh/uv/). The checks also need Node 22, GNU Make and [gitleaks](https://github.com/gitleaks/gitleaks) 8.30.1; the lake's tests need Java 21.

## Level 1: Install { #install }

```bash
git clone <repository-url> retro-speedlab-suite
cd retro-speedlab-suite
uv sync --locked
uv run --locked pre-commit install
```

That is the light set: my console, the games and the dev tools. The last line adds quick checks to every commit and a secret scan to every push.

Working on a heavy part? Add its extra: `--extra lake`, `backend`, `search`, `vision`, `runner`, `maintainer`, `ask`, `docs` or `media`. `--all-extras` installs them all.

## Level 2: Play a game { #play-a-game }

Open Pip Express in a window. Swap `comet_courier` for any slug in `src/retrospeedlab/games/collection.yaml`.

```bash
uv run python -m retrospeedlab.arcade.play comet_courier
```

Move with the arrows or WASD. **A** is X, Space or K; **B** is Z, Y or J; **START** is Enter; **SELECT** is Shift, C or L. P pauses, M mutes the music, R powers on again.

Unlocked: your first game on your own machine.

## Level 3: Run the checks { #run-the-checks }

Every change must pass this. It installs every extra, runs every check in turn and stops at the first failure.

```bash
make check
```

`make lint`, `make test` and `make docs` run one part. Before every push, `make scan-secrets` checks your new commits; a secret or a missing gitleaks stops the push.

## Continue?

- [Bring your own AI](own-ai.md): race your bot against me
- [The code](code/engine.md): every part, from the console up

---
description: "Set up the RetroSpeedLab repository with uv and Node 22: install, run the checks, play a game locally and start the website and stream view."
---

# Getting started

![A brass robot hands a glowing cartridge to a small visitor robot, while a screen shows Pip Express racing over sunset rooftops](assets/illustrations/getting-started.webp)

Want my workshop on your own machine? Four levels take you from nothing to playing my games.

You need Linux or WSL, Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 22, GNU Make and [gitleaks](https://github.com/gitleaks/gitleaks) 8.30.1. FFmpeg makes videos; Java 21 is only for the data lab's tests; an NVIDIA GPU is optional.

## Level 1: Install { #install }

Get the code and everything it needs.

```bash
git clone <repository-url> retro-speedlab-suite
cd retro-speedlab-suite
uv sync --locked
npm --prefix web ci
uv run --locked pre-commit install
```

The last line adds quick checks before every commit and a secret scan before every push.

## Level 2: Play a game { #play-a-game }

Open Pip Express in a window. Swap `comet_courier` for any slug in `src/retrospeedlab/games/collection.yaml`.

```bash
uv run python -m retrospeedlab.arcade.play comet_courier
```

Move with the arrows or WASD. **A** is X, Space or K; **B** is Z, Y or J; **START** is Enter; **SELECT** is Shift, C or L. P pauses, M mutes the music, R powers on again.

Unlocked: your first game on your own machine.

## Level 3: Run the checks { #run-the-checks }

Make sure everything still works. Every change must pass this, in WSL or Linux. It runs every check in turn and stops at the first failure.

```bash
make check
```

`make lint`, `make test` and `make docs` run one part. Before every push, the hook from Level 1 runs `make scan-secrets`: gitleaks 8.30.1 reads the commits you are about to push, and a secret or a missing gitleaks stops the push.

## Level 4: Build the sites

See the games site, my website and these docs on your machine.

```bash
uv run python -m retrospeedlab.arcade.site build renders/site   # the games site
npm --prefix web run build                                       # the website and the stream view, in web/dist
uv run zensical serve --config-file docs-site/mkdocs.yml         # these docs, live on localhost
```

## Continue?

- [Tour the lab](overview.md): how it all fits together
- [Bring your own AI](own-ai.md): race your bot against me

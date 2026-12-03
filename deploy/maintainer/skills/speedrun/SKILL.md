---
name: speedrun
description: How the TAS search, the beam, the GPU kernels, the stage rewards and the lab work together, and who owns which part. Use for any change or question about src/retrospeedlab/search, the speedrun packages in src/retrospeedlab/games, or the runner's search and lab.
---

# Speedrun search

## How a game is searched

- The runner searches the games turn by turn. Each game's speedrun package (`src/retrospeedlab/games/speedrun/<slug>.py`) describes its state machine: a Menu, then one Stage per level, each with a goal, a reward, failure and clear.
- A Stage's reward is the game's `progress()` above the best progress reached so far in that stage. Progress that drops and comes back pays nothing.
- Core's search (`src/datenwissenschaften/speedrun/`) splits a level into pieces at checkpoints. It explores with archives, beams and look-ahead jobs, and keeps a piece only when the movie replays frame-exact from power-on.
- **The beam** expands every node with every macro. On the cartridge it steps the real game. With a GPU kernel (`speedrun/kernels/<slug>/kernel.py`, compiled for CPU or CUDA) it steps thousands of copies at once. The kernel must judge every frame exactly like the state machine. Each beam node carries the kernel's memory, which holds the stage's best progress, into the next layer.
- **The lab** starts a Claude Code session only when a game's search has made no progress for some hours. Otherwise the stream shows Best runs. A lab change ships only when the checks pass and the movie still replays.

## Who owns what

- **Core, engine and the runner** are yours to fix.
- **Speedrun packages and kernels in games** (`speedrun/`): fix bugs there with tests. Behaviour the search depends on, such as rewards, macros and goals, changes only with evidence in the report.
- **Cartridges** (`games/<slug>/`): change one only when the owner asks, a ratings task names it, a bug breaks the game or a music round settles (the music-round skill). Every change bumps the game's version and CHANGELOG.

## Before you merge

- Run the kernel tests: `tests/test_kernels.py` in games and `tests/test_kernel.py` in core. The CUDA tests skip without a GPU, so say that the GPU path did not run.
- A core API change that games or the runner call needs both pull requests merged together, core first.
- Never merge into the engine, the search, the games or the runner during a lab window: 01:35 UTC for 45 minutes, every third day of the month (1, 4, 7, …).

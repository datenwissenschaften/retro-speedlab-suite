---
description: "The RetroSpeedLab engine: a deterministic 8-bit console on Pyxel with 2 KiB of RAM, 60 frames per second and a cartridge contract every game follows."
---

# Engine

Every game I build runs on one small machine: a tiny screen, eight buttons and a sliver of memory. Same buttons, same start, every time. That is what makes every run provable.

## How it works

- The machine never surprises: the same button presses always play out the same game.
- A list of button presses is a "movie". Playing it back from power-on proves a run, mine or yours.
- Games may use only a short list of safe tools, so no game can cheat or reach your computer.

## For engineers

`src/retrospeedlab/engine/` is the console every game runs on: a deterministic 8-bit machine on [Pyxel](https://github.com/kitao/pyxel). The search runs thousands of them headless; Pyxel draws the screens, videos and browser builds.

| Spec    | Value                                      |
| ------- | ------------------------------------------ |
| Screen  | 256 × 240 pixels, 16 colours               |
| Memory  | 2 KiB of RAM, the whole game state         |
| Speed   | 60 frames per second                       |
| Buttons | B, SELECT, START, UP, DOWN, LEFT, RIGHT, A |

### The cartridge contract

A cartridge is the `cartridge` module of its game package. `load_cartridge` checks that it exposes:

| Name                               | Meaning                                                              |
| ---------------------------------- | -------------------------------------------------------------------- |
| `TITLE`, `VERSION`                 | The title and a semantic version like `2.0.4`                        |
| `RAM_SIZE = 2048`                  | All state lives in RAM, so `bytes(ram)` is a savestate               |
| `SPRITES`                          | `name: (bank, x, y, width, height)` for the site and knowledge pages |
| `reset(ram, unlocked)`             | Powers on; `unlocked` offers endless mode after a first win          |
| `step(ram, buttons)`               | Advances one frame with the buttons held                             |
| `level(ram)`                       | The current level, from 0                                            |
| `won(ram)`                         | True from the frame the campaign is won                              |
| `endless(ram)`                     | True during an endless run                                           |
| `hero(ram)`                        | `(area, x, y)` of the hero, or `None` off the play field             |
| `camera(ram)`                      | The world position at the screen's top-left                          |
| `dead(ram)`                        | True when the hero goes down or the run is lost                      |
| `draw(ram)`                        | Draws the screen with Pyxel                                          |
| `load_assets()`, `play_sound(ram)` | Optional: art and sound                                              |
| `TAKES`, `load_take(take)`         | Optional: the music takes under test, current one first              |

Buttons arrive as booleans in the order `("B", None, "SELECT", "START", "UP", "DOWN", "LEFT", "RIGHT", "A")`; the empty slot is never pressed. RAM byte 0 is the mode; mode 0 is the title.

Music uses channels 0 to 2 and effects channel 3, so M mutes only the music. The browser page names the take; an unknown take stops the game rather than play silence. Takes live outside RAM, so a run replays the same with any take.

### The sandbox

The engine reads the cartridge and `shared/` source before loading and refuses it when:

- it imports anything but `bisect`, `collections`, `dataclasses`, `functools`, `heapq`, `itertools`, `math`, `operator`, `numpy`, `pyxel`, its own package and `shared/`;
- it calls `open`, `exec`, `eval`, `compile`, `__import__`, `getattr`, `setattr`, `delattr`, `globals`, `locals` or `vars`, uses a dunder name other than `__slots__`, or uses numpy's file functions such as `load`, `save`, `fromfile` and `memmap`;
- it uses a Pyxel name outside the allow-list, or imports `pyxel` under another name;
- the cartridge's own `reset`, `step`, `level` or `won` name Pyxel. They run headless on RAM alone.

### Movies and verification

A **movie** is msgpack: cartridge, version, start RAM and one button byte per frame. `record` makes one, `replay` plays it; a movie of another version replays only when asked.

The **verifier** replays raw inputs from power-on and reports the winning frame. It refuses runs over 30 minutes. The backend runs it in a locked-down subprocess for every highscore. Try it from `src/`:

```bash
cd src
python -m retrospeedlab.engine.verify retrospeedlab.games.comet_courier.cartridge < run.inputs
# {"cartridge": "retrospeedlab.games.comet_courier.cartridge", "version": "2.0.5", "won_at": <winning frame>}
```

### Videos and browser builds

```bash
uv run python -m retrospeedlab.engine.cli video "$PWD/src/retrospeedlab/games" "$PWD/run.movie" "$PWD/run.mp4" libx264
uv run python -m retrospeedlab.engine.cli web "$PWD/src/retrospeedlab/games" retrospeedlab.games.comet_courier.cartridge "$PWD/renders/web"
```

`video` encodes a movie with FFmpeg at twice the size, with two audio tracks, the full mix and the effects alone, using `libx264` or `h264_nvenc` on an NVIDIA GPU. `web` builds one game with the Pyxel web launcher.

`engine/demo/` is a one-game collection for the tests.

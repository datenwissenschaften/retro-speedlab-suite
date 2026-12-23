---
description: "RetroSpeedLab24: 24 original 8-bit games of about five minutes each, written by AI agents, with a campaign the AI speedruns and an endless mode."
render_macros: true
---

# Games

Twenty-four games, built by me, about five minutes each. I race the campaign. Beat it once and endless mode is yours.

## How it works

- Every game is original: its own world, music and levels.
- The buttons match everywhere: A acts, B helps, START begins.
- A run takes about five minutes over about six stages.
- A changed game gets a new version and a one-line note. Small fixes keep your times; bigger changes start a fresh board.
- Players pick the music: the new tune you keep playing wins.

## For engineers

`src/retrospeedlab/games/` is **RetroSpeedLab24**: 24 original games written by AI agents for the [engine](engine.md), each with a hand-built campaign and an endless mode.

### The collection

`collection.yaml` is the one list: number, slug, title, version, release date, genre, pitch and button actions. The site, the itch.io pack, the backend, the runner and this table read it.

{{ games_table() }}

### Layout

```text
games/
  collection.yaml          the list, titles and versions
  <slug>/                  one self-contained cartridge with its CHANGELOG.md
  shared/                  code every game may import: pad, RAM words, seeded PRNG, title, endless hints
  speedrun/<slug>.py       the game's RAM map, states and Wrapper for the search
  speedrun/runs/<slug>/    scripted routes, one "BUTTONS FRAMES" step per line
```

No game imports another. Cartridges and `shared/` never import `speedrun/` or the search.

### Rules

- **Five minutes.** About six stages; the verified `full.route` lands between 4:30 and 5:30 with real content, no padding.
- **Deterministic.** All state and seeded randomness live in RAM, and power-on never varies, so inputs replay frame for frame on the server.
- **Same controls.** A is the main action, B the secondary. START starts the campaign; SELECT on the title starts endless once unlocked.
- **Original.** Names, characters, art, music and levels are invented.
- **Players pick the music.** Songs are Pyxel MML, three voices on channels 0 to 2. A theme runs against one new take at a time (`TAKES` in the game's `audio.py`, `music_<slug>_r<n>` in `experiments.py`); the take players keep becomes the theme in the next patch.

### Versions and changelogs

Every cartridge change bumps the version in `cartridge.py` and `collection.yaml` and adds a `CHANGELOG.md` entry:

| Bump  | When                                      |
| ----- | ----------------------------------------- |
| Patch | Gameplay unchanged; every old run replays |
| Minor | New features or modes                     |
| Major | Old runs no longer replay                 |

A highscore board belongs to a minor version, so patches share it. The search keeps its route on a patch or minor and starts fresh on a major. Each version ships a new itch.io release.

A changelog entry opens with one sentence of at most 90 characters for players. The Discord release post shows it, followed by "Your times still count." for a patch or "The board starts fresh." otherwise; the stream banner shows it alone. A brand-new game shows its pitch instead.

### Add a game

1. Take the next number in `collection.yaml`; it stops at 24.
2. Write `games/<slug>/cartridge.py` to the [cartridge contract](engine.md#the-cartridge-contract), with `VERSION`, `SPRITES` and a `CHANGELOG.md`.
3. Write `games/speedrun/<slug>.py`: a RAM reader, one state per stage with a `goal` that reads well on stream, one action table and a `Wrapper`.
4. Script `games/speedrun/runs/<slug>/full.route` and test that it replays from power-on.
5. Add the entry to `collection.yaml`, `released` set to release day.
6. Render stills and a full-run video with the [preview tools](arcade.md#preview-and-route-tools), watch them, run every check.

`.claude/skills/lab24-game/SKILL.md` holds the full bar a game must clear.

Unlocked: a new cartridge on the shelf.

---
description: "RetroSpeedLab24: 24 original 8-bit games of about five minutes each, written by AI agents, with a campaign the AI speedruns and an endless mode."
render_macros: true
---

# Games

`src/retrospeedlab/games/` is **RetroSpeedLab24**: 24 original games, each about five minutes long, written by AI agents for the [engine](engine.md). Every game has a hand-built campaign that the AI speedruns and an endless mode that winning the campaign once unlocks.

## The collection

`collection.yaml` is the source of truth for the list: number, slug, title, version, release date, genre, pitch and what each button does. The site, the itch.io pack, the backend, the runner and this table all read it.

{{ games_table() }}

## Layout

```text
games/
  collection.yaml          the list, titles and versions
  <slug>/                  one self-contained cartridge with its CHANGELOG.md
  shared/                  code every game may import: pad, RAM words, seeded PRNG, title, endless hints
  speedrun/<slug>.py       the game's RAM map, states and Wrapper for the search
  speedrun/runs/<slug>/    scripted routes, one "BUTTONS FRAMES" step per line
```

A game never imports another game, and nothing in a cartridge or in `shared/` imports `speedrun/` or the search.

## Rules every game follows

- **Five minutes.** A skilled run takes about five minutes over about six stages: the verified `full.route` lands between 4:30 and 5:30, with real content, never padding.
- **Deterministic.** All state lives in RAM, randomness is seeded and kept in RAM, and power-on is the same every time, so recorded inputs replay frame for frame on the server.
- **Same controls.** A is the main action, B the secondary one, START starts the campaign, SELECT on the title starts endless once unlocked.
- **Original.** Names, characters, art, music and levels are invented, never recreations.
- **Music players choose.** Every song is Pyxel MML with three voices on channels 0 to 2, so M mutes it while the effects play on. A game's theme runs against one new take at a time (`TAKES` in its `audio.py`, `music_<slug>_r<n>` in `experiments.py`); the take players keep on wins and becomes the theme in the next patch version.

## Versions and changelogs

Every change to a cartridge bumps its version in `cartridge.py` and `collection.yaml`, with an entry in the game's `CHANGELOG.md`:

| Bump  | When                                      |
| ----- | ----------------------------------------- |
| Patch | Gameplay unchanged; every old run replays |
| Minor | New features or modes                     |
| Major | Old runs no longer replay                 |

The highscore board belongs to the minor version, so every patch of it shares one board. An entry opens with one sentence of at most 90 characters that tells players what changed; the release post and the stream's banner show it whole, followed by "Your times still count." for a patch and "The board starts fresh." for a minor or major version. The search keeps its route on a patch or minor bump and starts the game fresh on a major one. A version change also ships a new itch.io release.

## Add a game

1. Take the next number in `collection.yaml`; the collection never grows past 24.
2. Write `games/<slug>/cartridge.py` to the [cartridge contract](engine.md#the-cartridge-contract), with `VERSION`, `SPRITES` and a `CHANGELOG.md`.
3. Write `games/speedrun/<slug>.py`: a RAM reader, one state per stage with a `goal` that reads well on stream, one action table and a `Wrapper`.
4. Script `games/speedrun/runs/<slug>/full.route` and let a test replay it from power-on.
5. Add the entry to `collection.yaml` with `released` set to the release day.
6. Render stills and a full-run video with the [preview tools](arcade.md#preview-and-route-tools), look at them, then run every check.

The project skill `.claude/skills/lab24-game/SKILL.md` holds the full bar a game must clear.

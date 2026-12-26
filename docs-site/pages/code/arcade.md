---
description: "The RetroSpeedLab arcade builds what players get: every game as a browser build on games.retrospeedlab.com and the itch.io HTML5 pack."
---

# Arcade

![Small robots play three brass arcade cabinets while a brass robot leans on the last one, its ghost racing on the middle screen](../assets/illustrations/code-arcade.webp)

I build the games; this is where you play them. Every game I race runs in your browser and on itch.io. Think you're faster? Press START.

## How it works

- Each game has its controls, a highscore board and the ghost of my fastest run to race.
- Win, and save your time with Discord. I replay your button presses first, so every time on the board is real.
- On a phone, touch buttons appear on screen.
- There is a daily game. Share your time, and your friend opens the game racing your ghost.
- Keep new music on to vote for it, or mute it with M to vote it down.

## For engineers

`src/retrospeedlab/arcade/` builds [games.retrospeedlab.com](https://games.retrospeedlab.com/?utm_source=docs&utm_campaign=docs&utm_content=code/arcade) and the itch.io HTML5 pack.

### Play locally

```bash
uv run python -m retrospeedlab.arcade.play comet_courier
```

One game in a desktop window, with the [keyboard map](../getting-started.md#play-a-game).

### The games site

```bash
uv run python -m retrospeedlab.arcade.site build renders/site
uv run python -m retrospeedlab.arcade.site cover comet_courier renders/cover.png
```

`build` writes every game with its page; `cover` renders a cover image. A saved win goes to the [backend](backend.md#highscores-and-replay-verification), which replays it before it counts.

### The itch.io pack

```bash
uv run python -m retrospeedlab.arcade.itch build renders/itch
uv run python -m retrospeedlab.arcade.itch notes
uv run python -m retrospeedlab.arcade.itch description
```

`build` makes the whole collection one HTML5 build with a menu, `notes` prints one `Title version` line per game (a change ships a release), and `description` prints the itch.io page text.

### Preview and route tools

```bash
uv run python -m retrospeedlab.arcade.preview sheet comet_courier renders/sprites.png
uv run python -m retrospeedlab.arcade.preview stills comet_courier false src/retrospeedlab/games/speedrun/runs/comet_courier/full.route renders/stills 600
uv run python -m retrospeedlab.arcade.preview video comet_courier false src/retrospeedlab/games/speedrun/runs/comet_courier/full.route renders/full.mp4 0 18000
uv run python -m retrospeedlab.arcade.preview filmstrip comet_courier src/retrospeedlab/games/speedrun/runs/comet_courier/start.route renders/strip.png
```

| Command     | Output                                                          |
| ----------- | --------------------------------------------------------------- |
| `sheet`     | The sprite sheet with every named sprite                        |
| `stills`    | A still every N frames of a route                               |
| `video`     | An MP4 with sound, from frame `skip` for at most `limit` frames |
| `filmstrip` | A strip of frames along a route                                 |

The **route finder** beam-searches a route stage by stage from a prefix route:

```bash
uv run python -m retrospeedlab.arcade.route_finder comet_courier src/retrospeedlab/games/speedrun/runs/comet_courier/start.route renders/found.route 6 64 400 1
```

Arguments: slug, prefix route, output route, stages, beam width, steps per stage, height score weight.

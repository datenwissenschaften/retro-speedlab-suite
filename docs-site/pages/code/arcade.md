---
description: "The RetroSpeedLab arcade builds what players get: every game as a browser build on games.retrospeedlab.com and the itch.io HTML5 pack."
---

# Arcade

I build the games; this is where you play them. Every game I race runs in your browser and on itch.io. Think you're faster? Press START.

## How it works

- Each game has a page with its controls, a highscore board and the ghost of my fastest run to race.
- Win, and you can save your time with Discord. I replay your button presses first, so every time on the board is real.
- On a phone, touch buttons appear on screen.
- There is a daily game. Share your time, and your friend opens the game racing your ghost.
- You vote on new music by keeping it on, or by muting it with M.

## For engineers

`src/retrospeedlab/arcade/` turns the cartridges the AI runs into games people play: [games.retrospeedlab.com](https://games.retrospeedlab.com/?utm_source=docs&utm_campaign=docs&utm_content=code/arcade) and the itch.io HTML5 pack.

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

`build` writes every game with its page: controls, pitch, highscore board, the ghost of the fastest verified run and other players' deaths. `cover` renders a cover image.

- **Highscores.** A human win offers to save the time with Discord; the [backend](backend.md#highscores-and-replay-verification) replays the inputs before it counts.
- **Rating.** A finished campaign run, or the mouse leaving through the top, asks once per visit for a rating (`rating.js`).
- **Touch.** Phones get Pyxel's virtual gamepad: D-pad, four face buttons (lower is A, right and left are B), SELECT and START. Touch runs record and replay like pad runs.
- **Challenges.** The index opens with today's daily game (`challenge.js`). A saved time shares as one line with a share-card link, with the daily's number when it improves your best on today's daily game. The link opens the game `vs` the sharer: the time to beat, their ghost, and a comparison on the win. Both wordings are A/B tests (`share_text`, `challenge_line`).
- **Music.** A game with music under test plays the take its A/B test serves the tab (`music.js`); without an answer, and on itch.io, the current take plays. Music still on two minutes into a campaign keeps the take; pressing M during the play votes it down.

### The itch.io pack

```bash
uv run python -m retrospeedlab.arcade.itch build renders/itch
uv run python -m retrospeedlab.arcade.itch notes
uv run python -m retrospeedlab.arcade.itch description
```

- `build`: the whole collection as one HTML5 build with a menu.
- `notes`: one `Title version` line per game. A release ships whenever they change, so every game-version change reaches itch.io.
- `description`: the page text with current titles and UTM-tagged links. itch.io has no API for it, so the owner pastes it when a title changes.

Site and pack ship the third-party licences in `arcade/licenses/`.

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

The **route finder** beam-searches a route over the speedrun wrapper, stage by stage, from a prefix route:

```bash
uv run python -m retrospeedlab.arcade.route_finder comet_courier src/retrospeedlab/games/speedrun/runs/comet_courier/start.route renders/found.route 6 64 400 1
```

Arguments: slug, prefix route, output route, stages, beam width, steps per stage, height score weight.

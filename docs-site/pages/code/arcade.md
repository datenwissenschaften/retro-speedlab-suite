---
description: "The RetroSpeedLab arcade builds what players get: every game as a browser build on games.retrospeedlab.com and the itch.io HTML5 pack."
---

# Arcade

`src/retrospeedlab/arcade/` builds everything players get from the same cartridges the AI runs. The games are browser-only: [games.retrospeedlab.com](https://games.retrospeedlab.com/?utm_source=docs&utm_campaign=docs&utm_content=code/arcade) and the itch.io HTML5 pack.

## Play locally

```bash
uv run python -m retrospeedlab.arcade.play comet_courier
```

Opens one game in a desktop window with the keyboard map from [Getting started](../getting-started.md#play-a-game).

## The games site

```bash
uv run python -m retrospeedlab.arcade.site build renders/site
uv run python -m retrospeedlab.arcade.site cover comet_courier renders/cover.png
```

`build` writes every game as a browser build with its page: controls, the pitch, the highscore board, the ghost of the fastest verified run and other players' deaths. When a human wins, the page offers to save the time with Discord, and the [backend](backend.md#highscores-and-replay-verification) replays the inputs before the run counts. When a campaign run ends, or the mouse leaves through the top of the window, the page asks once per visit for a rating beside the game (`rating.js`). `cover` renders a game's cover image.

On a touch screen the page shows Pyxel's virtual gamepad: a D-pad, four face buttons (the lower one is A, the right and left ones are B) and SELECT and START below. It presses the same gamepad buttons as a real pad, so a touch run records and replays like any other.

The index opens with today's daily game (`challenge.js`). A saved time shares as one line of text with its share-card link, numbered when it is a new best in today's daily. A share link opens the game with the sharer's run as `vs`: the page names the time to beat, the ghost plays that run, and the win dialog compares the new time with it. Both wordings are A/B tests (`share_text`, `challenge_line`).

A game whose music is under test plays the take its A/B test serves this browser tab (`music.js`); without an answer, and on itch.io, the current take plays. A campaign play started with the music on votes for its take: it counts as kept when the music is still on after two minutes, and pressing M before then votes it down.

## The itch.io pack

```bash
uv run python -m retrospeedlab.arcade.itch build renders/itch
uv run python -m retrospeedlab.arcade.itch notes
uv run python -m retrospeedlab.arcade.itch description
```

`build` makes the whole collection one HTML5 build with a menu. `notes` prints one `Title version` line per game; a release ships whenever those notes change, so every game-version change reaches itch.io. itch.io has no API for a project's description, so `description` prints the page text with every game's current title and UTM-tagged links to the site, for the owner to paste into the project's edit page whenever a game's title changes.

The site and the pack ship the licences of the bundled third-party software from `arcade/licenses/`.

## Preview and route tools

The tools a game author uses to look at a game before it ships:

```bash
uv run python -m retrospeedlab.arcade.preview sheet comet_courier renders/sprites.png
uv run python -m retrospeedlab.arcade.preview stills comet_courier false src/retrospeedlab/games/speedrun/runs/comet_courier/full.route renders/stills 600
uv run python -m retrospeedlab.arcade.preview video comet_courier false src/retrospeedlab/games/speedrun/runs/comet_courier/full.route renders/full.mp4 0 18000
uv run python -m retrospeedlab.arcade.preview filmstrip comet_courier src/retrospeedlab/games/speedrun/runs/comet_courier/start.route renders/strip.png
```

| Command     | Output                                                                     |
| ----------- | -------------------------------------------------------------------------- |
| `sheet`     | The sprite sheet with every named sprite                                   |
| `stills`    | A still every N frames of a route                                          |
| `video`     | A route as an MP4 with sound, from frame `skip` for at most `limit` frames |
| `filmstrip` | A strip of frames along a route                                            |

The **route finder** scripts a route with a beam search over the game's speedrun wrapper, stage by stage, from a prefix route:

```bash
uv run python -m retrospeedlab.arcade.route_finder comet_courier start.route found.route 6 64 400 1
```

Its arguments are the slug, the prefix route, the output route, the number of stages, the beam width, the search steps per stage and the score weight of height.

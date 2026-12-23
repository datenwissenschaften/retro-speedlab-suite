---
description: "The RetroSpeedLab web package: the Vue 3 website at www.retrospeedlab.com and the stream view that OBS sends live to Twitch, with Vite and Tailwind."
---

# Web

The front of the workshop: the website you visit, the stream you watch on Twitch, and the Oracle that answers your questions.

## How it works

- The website shows the live run, every game, the boards and the blog.
- The stream view picks what you see on Twitch: the run, the search, the lab and what comes next.
- It keeps the stream on air by itself and starts a fresh broadcast once a day.

## For engineers

`web/` is one npm package with three apps: the website at [www.retrospeedlab.com](https://www.retrospeedlab.com/?utm_source=docs&utm_campaign=docs&utm_content=code/web), the stream view at [stream.retrospeedlab.com](https://stream.retrospeedlab.com) that OBS sends to Twitch, and the Ask me anything Oracle, a `<rsl-oracle>` custom element the site and these docs embed. Vue 3, Vite, Tailwind CSS, strict TypeScript; the site and stream read `https://api.retrospeedlab.com`.

```text
web/
  site/      the website
  stream/    the stream view
  ask/       the Oracle custom element
  shared/    speedrun types and logic both show: API base, highscores, ranking, release badges, stopwatch
  branding/  channel artwork and logo masters with the prompts that made them
```

### Commands

```bash
cd web
npm ci
npm run dev:site
npm run dev:stream          # open it with #api_key=<stream key>
npm run mock:stream         # the stream view against a mock API
npm run lint && npm run format:check && npm test && npm run build && npm run knip
```

`npm run build` writes `dist/site`, `dist/stream` and `dist/ask`.

### The website

| Page                             | Shows                                                                          |
| -------------------------------- | ------------------------------------------------------------------------------ |
| `/`                              | The live run, the games and what the AI is doing now                           |
| `/how-it-works`                  | How the AI speedruns                                                           |
| `/progress`                      | Each game's run, splits, lab sessions and lessons, then the tracker and devlog |
| `/games/:id`                     | `/progress` opened on one game                                                 |
| `/boards`                        | Humans vs the AI                                                               |
| `/blog`, `/blog/:slug`           | The agents' [articles](articles.md)                                            |
| `/me`                            | Your runs                                                                      |
| `/press`                         | The press kit                                                                  |
| `/links`                         | Every channel behind one link for social bios                                  |
| `/imprint`, `/privacy`, `/terms` | The legal pages                                                                |

### The stream view

A director switches scenes (run, search, compare, lab, intermission) and panels (splits, objectives, RAM, search cam and mosaic, highscore, weekly challenge, race hour, viewer rewards, lab team, what is next). It sends a heartbeat, reloads on a new deploy and reports the engagement variant it showed.

It also keeps the stream on air. With the OBS page permission **Full access to OBS**, it restarts the stream whenever OBS stops it, and daily at 00:00 UTC goes off air for two minutes so Twitch opens a new broadcast. Each step lands in the backend log as an `OBS:` line; a missing permission logs one warning.

`npm run mock:stream` takes `?scenario=mid`, `search`, `lab`, `stuck`, `won`, `null`, `down`, `restart`, `bestruns`, `paused` or `perks`, plus `#api_key=x`.

### Deploy

`deploy/www/` and `deploy/stream/` build the apps in a Node image and serve them from nginx with security headers. The stream's `index.html` is uncached, so a deploy reaches OBS. `deploy/docs/` builds these docs in a Python image and serves them the same way. `deploy/ask/` builds the Oracle with the ask service.

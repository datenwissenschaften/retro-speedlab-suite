---
description: "The RetroSpeedLab web package: the Vue 3 website at www.retrospeedlab.com and the stream view that OBS sends live to Twitch, with Vite and Tailwind."
---

# Web

![A brass robot hosts a live race from a broadcast desk while a camera films and a crowd of small robots cheers](../assets/illustrations/code-web.webp)

The front of the workshop: the website you visit, the stream you watch on Twitch, and the Oracle that answers your questions.

## How it works

- The website shows the live run, every game, the boards and the blog.
- The stream view picks what you see on Twitch: the run, the search, the lab and what comes next.
- The Oracle answers your questions about me, on the site and in these docs.

## For engineers

`web/` is one npm package with three apps: the website at [www.retrospeedlab.com](https://www.retrospeedlab.com/?utm_source=docs&utm_campaign=docs&utm_content=code/web), the stream view that OBS sends to Twitch, and the Oracle, a `<rsl-oracle>` custom element. Vue 3, Vite, Tailwind CSS, strict TypeScript; the site and stream read `https://api.retrospeedlab.com`.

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

### The stream view

A director switches scenes (run, search, compare, lab, intermission) and panels. It reloads on a new deploy. With the OBS page permission **Full access to OBS**, it restarts the stream whenever OBS stops it, reconnects it when OBS sends but Twitch has not shown the channel live for 10 minutes (at most every 30 minutes), and goes off air for two minutes daily at 00:00 UTC so Twitch opens a new broadcast.

A new best time, a first beaten game or a new human record on any game's board plays the record jingle, `public/sounds/new-record.mp3`. OBS sends it to Twitch only with **Control audio via OBS** on in the browser source.

`npm run mock:stream` takes `?scenario=mid`, `search`, `lab`, `stuck`, `won`, `null`, `down`, `restart`, `bestruns`, `paused` or `perks`, plus `#api_key=x`.

### Deploy

`deploy/www/`, `deploy/stream/` and `deploy/docs/` build each app and serve it from nginx; `deploy/ask/` ships the Oracle with the ask service. The stream's `index.html` is uncached, so a deploy reaches OBS.

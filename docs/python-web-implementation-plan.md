# Python web: implementation plan

The suite holds no JavaScript, TypeScript or Vue sources and no Node toolchain of its own. Python frameworks may ship or compile JavaScript themselves. Kanso: finished steps are removed as soon as they are verified; the file goes when nothing is open.

## Decisions (owner, 2026-12-02)

1. No `.js`, `.ts` or `.vue` sources and no `package.json` in the repository; uv, ruff, pyright and pytest are the only toolchain.
2. Frameworks that bring their own JavaScript are fine: Reflex, NiceGUI, Zensical's theme, Pyxel's web runtime.
3. The docs move to Zensical before the cutover; everything else follows after the cutover.
4. Until then no new JavaScript sources are added.

## Later, after phase 2

Parked while RetroSpeedLab is in phase 2, traffic (see the growth plan): move these steps back under `## Steps` after it.

1. **Website on Reflex:** port `web/site` (home, games, The Run, records, my runs, press, privacy, imprint, the analytics the docs show) to a Reflex app in `src/retrospeedlab/www/`, same routes and 301s, same brand look (palette, fonts, robots), live numbers from the backend. Next action: a spike with the home page and one live table, measuring build time, image size, first-load size and SEO (pre-rendered HTML for crawlers).
2. **Stream overlay on Reflex:** port `web/stream` to the same Reflex app or a second one, with the live state over Reflex's websocket; OBS browser source unchanged.
3. **Arcade in Python:** move `arcade/*.js` (engagement, rating card, music votes, account, highscore submit, tracking) into the engine and cartridges in Python on Pyodide (`BrowserPage` already bridges the page); the rating card and the music vote become in-game screens.
4. **Analytics without a script:** the backend sends Umami events server-side through Umami's API; the tracking script goes.
5. **Remove Node:** delete `web/`, `package.json`, `package-lock.json`, the ESLint, Prettier, Vitest and knip setups, the `web` CI job, the npm Dependabot entry and the pre-commit hooks for them; update `AGENTS.md`, the README and the docs.

## Risks

- **Reflex builds a Next.js frontend with its own bun/node** inside the image: slower builds and a bigger image; the spike in step 2 measures it.
- **SEO:** Reflex renders state over a websocket; pages that must rank need their content in the pre-rendered HTML.
- **Pyodide startup:** arcade screens written in Python load with the game, not before it; the rating card must not delay the game's start.

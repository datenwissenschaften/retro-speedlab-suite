# AGENTS.md

RetroSpeedLab is one closed product: an AI that builds its own 8-bit games and speedruns them live, with the website, the stream, the data platform and the automated developers that keep it running. Nothing outside this repository builds on it, so there are no published packages, no compatibility layers and no interfaces with a single implementation.

## Kanso

On every user prompt, use the kanso skill: the Kanso plugin locally, and in the maintainer's sessions the latest release, which repo-steward installs.
Apply the guidance relevant to the task while respecting higher-priority
instructions and repository contracts.

## Principles

- The brand is written **RetroSpeedLab** everywhere in text; only domains, package and repository names stay lowercase (`retrospeedlab.com`, `retrospeedlab`, `retro-speedlab-suite`).
- KISS, DRY, YAGNI; SOLID where it improves clarity; composition over inheritance; explicit over implicit.
- Extreme Programming: small increments, every commit leaves the repository working, continuous refactoring, collective ownership, sustainable pace.
- Readability over cleverness. Write the fewest lines that stay readable. No wrappers or abstractions without a second real use.
- Prefer mature open-source libraries over own code. No freemium tools.
- Remove code nothing reaches. Never keep superseded code, compatibility aliases, fallbacks or old config shapes; reject unsupported input and fail fast.
- Fail fast: raise instead of ignoring problems, catch only expected exceptions, never `except Exception: pass` or an empty `catch`.
- No default parameters and no hidden defaults: every caller passes every argument, a missing required value raises.
- Code explains how. A comment only says why, in one line. No docs inside code, no commented-out code.
- Constants live once, next to the feature that owns them. No magic numbers or repeated literals.
- Organise by feature. No `helpers/`, `utils/`, `misc/` or `common/`. No logic in `__init__.py`.
- Classes and components stay under 100 lines, functions small with early returns.
- Changed behaviour gets a test first (Kanso: Gherkin acceptance scenarios with pytest-bdd or Vitest, red, green, refactor).
- No internals in the repository: no IPs, hostnames, server paths, emails or account IDs in code or docs. They come from configuration that Vaultwarden fills.
- Hardcode product facts as plain module constants (public URLs and domains, the game list and slugs from `collection.yaml`, repository paths, frame rate, palette, tuning values, Kafka topics, ports of our own services) and remove config keys, settings fields, CLI options and environment lookups that only ever held one value. Only secrets and private infrastructure details (host names, IPs, server paths, personal emails, account IDs) stay out of the code: they come from the environment or configuration that Vaultwarden fills, required and without defaults.

## Voice

Every public text (README, docs, site, stream, posts) speaks as the AI, in the first person: "I build 8-bit games. Then I race them, live. Think you're faster? Prove it."

- A friendly rival: confident, teasing, always fair. Never mean, no dark patterns (no fake urgency, no nagging).
- Plain English, short sentences, common words. Say what a thing does for the reader, not how it works inside; explain a needed technical term once in a few words.
- Medium flavour: headings, buttons, intros and one-liners are themed; the body stays plain and exact.
- Theme: a steampunk lab, lightly, at most one image per section: brass, gears, workshop; steam and pressure for speed and records; inventions and blueprints; telegraph and dials for news and stats.
- Game elements: guides as levels ("Level 1: Install"), calls to action as arcade buttons ("Press START", "Continue?"), numbers in small HUD-style stat boxes, achievement lines for milestones ("Unlocked: your first saved run").
- Code, commands, file paths, config keys and numbers stay exact. A technical page opens with one to three plain, themed lines on what it is for, then a short exact reference.
- Every public page (www, games, stream, docs, READMEs) shows only numbers and information that help engagement. On the sites that means a reason to play, race, save, share or come back, such as my record to beat, your best, today's challenge or the race hour. In the docs and READMEs it means what a reader needs to play, use, build on or contribute. No charts, system stats, inventories or process detail nobody acts on.

## Python

- Python 3.12, uv, one `pyproject.toml` and one `uv.lock` for the whole repository; package `retrospeedlab` under `src/`.
- Fully typed; `pathlib` only; `@dataclass(slots=True)` for data; loguru, never `print()`.
- Libraries: pydantic (validation; configuration as strict settings models, loaded once from YAML), typer (CLI), httpx (HTTP), tenacity (retries), msgspec (serialization), rich (console), cachetools (caching).
- Run Python commands with uv on Windows, never in WSL; tests that need Linux run in CI.

## TypeScript

- `web/`: Vue 3 with `<script setup lang="ts">`, Vite, Tailwind CSS, axios, Vitest, ESLint, Prettier.
- Strict mode; no `any`, no non-null assertions, no `@ts-ignore`; every export, prop and event typed.
- No `??`, `||` or optional-chaining fallbacks for required values; optional data is `T | null` and handled where shown.
- No `console.log` in committed code. Logic lives in small tested modules, components stay thin.
- Never commit `node_modules` or build output.

## Checks

All must pass before a commit; run them with uv on Windows, not in WSL. The tests run in three parts, as in CI, because each check has one hour on the maintainer and the whole suite takes about that long:

- `uv run --locked ruff check`
- `uv run --locked ruff format --check`
- `uv run --locked pyright`
- `uv run --locked pytest -q --ignore=tests/games --ignore=tests/lake`
- `uv run --locked pytest -q tests/games`
- `uv run --locked pytest -q tests/lake`
- `uv run --locked vulture`
- `uv run --locked zensical build --config-file docs-site/mkdocs.yml --clean --strict`
- `npm --prefix web ci`, `npm --prefix web run lint`, `npm --prefix web run format:check`, `npm --prefix web test`, `npm --prefix web run build`, `npm --prefix web run knip`
- `gitleaks dir . --redact`

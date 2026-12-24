# Open source: implementation plan

The profile github.com/datenwissenschaften tells one story: **AI agents running a product**, with RetroSpeedLab as the proof. Every pinned repo is a part the suite uses, so its README can point at the running studio. The owner's sessions build and publish these repos. The maintainer pushes only to the suite, so every step here is tagged `(owner)`; once a package is published, the step that moves the suite onto it is the owner's too, and the suite's copy is deleted in that change.

## Decisions (owner, 2026-12-03)

1. **Audience:** engineers and data teams, and the owner's articles and talks; each repo is the demo behind a story.
2. **Used by the suite:** every pinned repo is used by the RetroSpeedLab suite, and every example, README and test in it uses RetroSpeedLab.
3. **Pins:** `retro-speedlab-suite`, `kanso`, `repo-steward`, `experimentation-toolkit`, `ops-gate`, `agentic-data-analyst`.
4. **Agentic A/B lives in `experimentation-toolkit`:** the statistics stay the core; an agent layer (MCP server and Claude Code skills) writes challengers, plans and decides tests, ships winners, removes losers from the code and explains results.
5. **The plan runner lives in `kanso`:** Kanso writes the plans and runs them, step by step through pull requests; the maintainer uses it.
6. **Forms:** Python libraries on PyPI, Claude Code plugins and skills, MCP servers, templates.
7. **Unused repos are archived:** `spark-asammdf`. `spark-data-quality` stays public and pinned in the suite, but not on the profile.
8. **Existing repos** get concise, professional READMEs that show the business value first.
9. **agentic-data-analyst replaces knotbase** everywhere: knotbase is archived and is not part of the suite.

## Steps

2. (owner) **Agentic A/B in experimentation-toolkit:** the suite runs 0.3.0 and its copies are gone. Visits and stream blocks are assigned with `hashed_variant` and the switchback functions, the engagement plan comes from `plan_portfolio`, every experiment is judged by `judge_experiment` (SRM-gated on the primary metric's counts), the search bandit allocates with `thompson_allocation` and `apportion`, and deploys are checked with `detect_harm`. The agent layer's MCP server ships in 0.3.0 too: the `agent` extra's `experimentation-toolkit-mcp` serves `size_experiment`, `plan_experiments`, `judge_experiment` and `explain_result`. What is left, both the owner's:
    - (owner) Claude Code skills in `experimentation-toolkit` that write a challenger, ship a winner and remove a loser from the code, as the suite's `deploy/maintainer/skills/music-round` does for music today. Next action: publish them with the toolkit.
    - (owner) repo-steward serving the toolkit's MCP server to the maintainer's sessions: their servers and allowed tools are fixed in `repo_steward/agent.py`, so a server the suite declares is never offered. Next action: once both ship, the suite installs the `agent` extra and `music-round` shrinks to the suite's own facts (`audio.py`, `TAKES`, `experiments.py`, the version bump) on top of the toolkit's skill.

    Later decision: the runner's turn holdout (`in_holdout` in `runner/allocation.py`) still hashes with SHA-256; the toolkit's BLAKE2b `in_holdout` would re-draw which turns are held out, so switch only at a clean break in the bandit-versus-holdout comparison.
3. (owner) **Profile:** the profile README, its banner and the READMEs of the pinned repos are done. Next action: set the six pins in GitHub's profile settings in this order: retro-speedlab-suite, kanso, repo-steward, experimentation-toolkit, ops-gate, agentic-data-analyst; archive `spark-asammdf`.
5. (owner) **Articles in four places:** a launch or weekly article publishes to datenwissenschaften.com/blog (the backend commits it to `datenwissenschaften.github.io`), www.retrospeedlab.com/blog (the same post, its images and its `sitemap.xml` entry, committed to the suite's main first with the same `WEBSITE_GITHUB_TOKEN`), LinkedIn and dev.to. www.retrospeedlab.com/blog renders the Markdown posts in `web/site/blog/posts` (front matter as `blog_markdown` writes it, plus an optional `canonical`) and prerenders `/blog` and `/blog/<slug>`; the nine posts published before it are copies whose `canonical` is their datenwissenschaften page. LinkedIn and dev.to wait until both blogs serve the post (on www, until its cover answers as a JPEG, because the site answers every path with its app page); dev.to's `canonical_url`, `main_image` and "First published on" line point to the RetroSpeedLab post. What is left, both the owner's:
    - (owner) in `datenwissenschaften.github.io`, a `canonical` front-matter field read by `scripts/blog.ts` and `src/seo.ts`, and `scripts/check-seo.mjs` accepting a canonical that points to retrospeedlab.com for those posts. Next action: once it ships, give the datenwissenschaften copy of each new post a `canonical` to its RetroSpeedLab page in `blog.website_files`.
    - (owner) let `WEBSITE_GITHUB_TOKEN` push to the suite's main: it has contents write since 2026-12-24, but main's ruleset (pull request and the `checks` status required) refuses its ref update with a 422 before any channel gets the article. Next action: add the token's owner to the ruleset's bypass list.

## Launch schedule

`python -m retrospeedlab.articles launch` drafts one launch article per repository, Mondays and Thursdays at 08:00, in this order (`LAUNCHES` in `articles/launches.py`). A launch goes out at the first run on or after its date once GitHub serves its README publicly; until then it waits and the next public launch due takes the run. The critic and the usual publishing to the blog, LinkedIn and dev.to follow.

| Repository              | URL                                                            | Earliest   |
| ----------------------- | -------------------------------------------------------------- | ---------- |
| ops-gate                | https://github.com/datenwissenschaften/ops-gate                | 2026-12-07 |
| kanso-runner            | https://github.com/datenwissenschaften/kanso/tree/HEAD/runner  | 2026-12-10 |
| repo-steward            | https://github.com/datenwissenschaften/repo-steward            | 2026-12-14 |
| experimentation-toolkit | https://github.com/datenwissenschaften/experimentation-toolkit | 2026-12-17 |
| agentic-data-analyst    | https://github.com/datenwissenschaften/agentic-data-analyst    | 2026-12-21 |

The dates assume the change merges before Monday 7 December 2026; if it merges later, move them to start on the Monday after the merge.

## Open

- A lakehouse template (outbox, Kafka, Spark Structured Streaming, Delta, Airflow 3, Grafana on Dokku) and the Delta quality gate for `spark-data-quality` would show the data platform side; not pinned.
- The engine and the TAS search would make a reinforcement-learning showcase; the largest effort and the furthest from the lead story.

## Risks

- **Leaks:** every repo is scanned with `gitleaks` and read for internals before it goes public: maintainer and deploy email addresses, host aliases and the secret inventory in `deploy/autodeploy/secrets.yaml`.
- **The maintainer changing its own packages:** once the harness and the runner are packages, fixes to them leave the suite; until their repos accept the maintainer's pull requests, those fixes are the owner's.

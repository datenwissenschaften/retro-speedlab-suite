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

1. (owner) **ops-gate on the servers:** the suite depends on `ops-gate==0.1.1`, the backend signs with `ops_gate.approval`, and the suite's own gate and updater are gone. Next action: merge the `deploy/ops/` changes, then run `deploy/ops/setup.sh` once (it needs Python 3.12 with `venv` on both servers). It installs ops-gate from PyPI into `/opt/ops-gate`, forces `ops-gate serve`, renames `backend.pub` to `approver.pub`, writes `/etc/ops-gate/approvals-url` and runs `ops-gate update` from `ops-updater.service`. Then check that the maintainer's `disk` tool answers on main and home-lab.
2. (owner) **kanso-runner in the maintainer:** repo-steward picks the plan steps with kanso-runner, and the suite's own plan parsing is gone. Next action: after step 3's redeploy, check that the next plan pull request still names its plan and step.
3. (owner) **Maintainer harness:** built. The maintainer app runs [repo-steward](https://github.com/datenwissenschaften/repo-steward) 0.2.0 from PyPI (step 7 moves the owner to its console), with RetroSpeedLab's `steward.yaml`, `brief.md` and product skills in `deploy/maintainer/`; `src/retrospeedlab/maintainer` is gone, the articles run as their own feature in the same container, and a scenario drives repo-steward's own clients against the backend's maintainer routes. Next action: merge the change, set `BACKEND_API_KEY` (the value of `UPLOAD_API_KEY`) for `retro-speedlab-maintainer` in the vault, and redeploy the maintainer app; then check that the worker logs "Every poll step was answered" and the `articles` process follows the article cards.
4. (owner) **Agentic A/B in experimentation-toolkit:** the suite runs 0.3.0 and its copies are gone. Visits and stream blocks are assigned with `hashed_variant` and the switchback functions, the engagement plan comes from `plan_portfolio`, every experiment is judged by `judge_experiment` (SRM-gated on the primary metric's counts), the search bandit allocates with `thompson_allocation` and `apportion`, and deploys are checked with `detect_harm`. Next action: the agent layer of decision 4. Later decision: the runner's turn holdout (`in_holdout` in `runner/allocation.py`) still hashes with SHA-256; the toolkit's BLAKE2b `in_holdout` would re-draw which turns are held out, so switch only at a clean break in the bandit-versus-holdout comparison.
5. (owner) **Ship Ask me anything:** built locally, nothing pushed or deployed. The suite pins `agentic-data-analyst==0.4.1` from PyPI and asks Claude Haiku 5.5. It has the nightly `ask-export` job (`lake/ask/`, a DuckDB snapshot of games, runs, records, highscores without names, Twitch and YouTube numbers, and a full-text index of the docs pages, uploaded to the Garage bucket `retro-speedlab-ask`), the app `retrospeedlab.ask` (`GET /api/challenge`, `POST /api/ask` behind an ALTCHA proof of work, and `oracle.js`, the `<rsl-oracle>` element from `web/ask/`) and the Dokku folder `deploy/ask/`. The website and the docs load `https://ask.retrospeedlab.com/oracle.js` (their CSP allows it); ask.retrospeedlab.com shows the same Oracle as a page. Answered questions go to the backend's `POST /live/oracle` with `ORACLE_FEED_KEY`, and the stream shows them without any name or address. There is no Discord `/ask`. Limits in `ask/costs.py`: 300 characters, 6 model rounds, 3 queries, $0.05 per answer, $2.00 a day, 5 questions an hour per visitor, 15 an hour per network, 20 a minute in all, 500 cached answers for a day. Next actions:
    - Create the Garage bucket `retro-speedlab-ask` next to `lake-keys.sh`: the lakehouse key may write to it, a new key for the ask app may only read it.
    - Create the Dokku app `retro-speedlab-ask` on the web server with persistent storage mounted at `/state` (the snapshots and the daily budget), the domain ask.retrospeedlab.com with its DNS record and certificate, and `dokku config:set` for `TRUSTED_PROXY_IPS`.
    - Add the vault items `ASK_ANTHROPIC_API_KEY` (a key of its own, in an Anthropic workspace with a monthly spend limit), `ASK_ALTCHA_KEY` (a random secret only the ask app knows; it signs the proof-of-work challenges), `ORACLE_FEED_KEY` (a random secret shared by the backend and the ask app), and `LAKE_ACCESS_KEY_ID@retro-speedlab-ask` and `LAKE_SECRET_ACCESS_KEY@retro-speedlab-ask` (the read-only key). Drop `ASK_DISCORD_KEY` if it was ever stored. Without `ORACLE_FEED_KEY` the backend starts with the stream's Oracle off.
    - Run `ask-export` once in Airflow before the first deploy: the app does not start without a snapshot.
    - Deploy the ask app before or with www and the docs: their pages load `oracle.js` from it, and until it is up they only lose the jar.
6. (owner) **Profile:** the profile README, its banner and the READMEs of the pinned repos are done. Next action: set the six pins in GitHub's profile settings in this order: retro-speedlab-suite, kanso, repo-steward, experimentation-toolkit, ops-gate, agentic-data-analyst; archive `spark-asammdf`.
7. (owner) **The owner's console:** built, nothing pushed or deployed. The maintainer runs repo-steward 0.2.0, whose `inbox` serves the console at `https://steward.retrospeedlab.com` in brass on ink (`console:` in `deploy/maintainer/steward.yaml`); requests, threads, plans, Bugsink alerts and ops approvals move there. Approve, Deny and Enable open the backend's `GET /maintainer/decisions/{component}`, which signs the owner in with Discord itself (code with PKCE, `identify`, consent every time) before `owner_decided` signs, then sends the owner back to `/?decided=<component>`; `/maintainer/actions`, `clicks.py` and the Discord interactions endpoint are gone. The articles board and the backend's Pause switch and A/B winners are console cards through the producer API with `CONSOLE_API_KEY`. Next actions, in order:
    - Add the vault items `CONSOLE_API_KEY` (a random secret for `retro-speedlab-backend` and `retro-speedlab-maintainer`), `CONSOLE_SESSION_SECRET` (random, at least 32 bytes), `VAPID_PRIVATE_KEY` (the console's Web Push key: the raw P-256 private key in base64url, as `npx web-push generate-vapid-keys` prints it), and `DISCORD_CLIENT_SECRET@retro-speedlab-maintainer` (the backend's Discord app); then `ssh <home-lab dokku> config:set --no-restart retro-speedlab-maintainer DISCORD_CLIENT_ID=<the backend's client id>`.
    - In the Discord developer portal, add the redirects `https://steward.retrospeedlab.com/auth/discord` and `https://api.retrospeedlab.com/maintainer/decisions/discord` to the backend's app.
    - Point the DNS name `steward.retrospeedlab.com` at the web server, then run `deploy/maintainer/console-setup.sh` once: the Dokku app `retro-speedlab-steward` on Main with its Let's Encrypt certificate, the restricted `steward-tunnel` user, the tunnel unit on the Home Lab, the worker's `127.0.0.1:18095` and the unbuffered nginx include. It needs Dokku 0.38 or newer on the Home Lab for `docker-options:add --process`.
    - Merge, let the backend and the maintainer redeploy, rebuild the maintainer once, and check: the console signs the owner in, the Pause card and an article card show, a request gets an answer, an ops proposal's Approve opens the decision page and the steward runs the approved step.
8. (owner) **Retire the owner's Discord channels:** only after step 7 is verified live. The code no longer posts to the maintainer channel or asks anything in the promotion channel; the channels, `DISCORD_MAINTAINER_CHANNEL`, `DISCORD_PROMOTION_CHANNEL`, `DISCORD_PUBLIC_KEY`, the maintainer's `DISCORD_BOT_TOKEN` and the interactions endpoint URL in the Discord portal stay until then. Next action, once the owner says so: archive the two channels and remove those values from the vault, `secrets.yaml` and the apps.
9. **Articles in four places:** a launch or weekly article publishes today to datenwissenschaften.com/blog (the backend commits it to `datenwissenschaften.github.io`), LinkedIn and dev.to, whose canonical link is the datenwissenschaften post. A RetroSpeedLab blog with the datenwissenschaften copy pointing back needs:
    - a blog on www.retrospeedlab.com: `web/site` is a Vue SPA without Markdown or prerendered pages, so it needs a Markdown route and prerendered article pages for search engines and dev.to's canonical;
    - the backend's `articles/blog.py` writing the post to both sites, and dev.to's `canonical_url` moving to the RetroSpeedLab post;
    - in `datenwissenschaften.github.io`, a `canonical` front-matter field read by `scripts/blog.ts` and `src/seo.ts`, and `scripts/check-seo.mjs` accepting a canonical that points to retrospeedlab.com for those posts.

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

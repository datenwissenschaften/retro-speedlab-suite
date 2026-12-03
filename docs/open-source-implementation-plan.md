# Open source: implementation plan

Parts of the suite that are worth reusing become their own public repos on github.com/datenwissenschaften. They show the consultancy's work (data platforms, experimentation, LLM agents, MLOps), and the suite then depends on them as pinned packages, like it already does on `experimentation-toolkit` and `pyspark-data-quality`. The maintainer pushes only to the suite, so it prepares each part inside the suite. The `(owner)` steps create, fill and publish the other repos, and the owner or a session started by the owner carries them out.

## Decisions (owner, 2026-12-03)

1. Anything that suits the business can be published: libraries, Claude Code skills and plugins, agent harnesses, templates.
2. Every example, README and test in an extracted repo uses RetroSpeedLab as its worked example.
3. The current pinned repos may be replaced or updated; the archived `RetroSpeedLab/retro-speedlab-core` and `RetroSpeedLab/retro-speedlab-lakehouse` pins go first.
4. A part that moves out is deleted from the suite once the suite depends on its package (no copies).

## Steps

1. (owner) **Pins:** replace the two archived pins with `datenwissenschaften/retro-speedlab-suite` and `datenwissenschaften/kanso`.
2. **Ops gate free of product facts:** `maintainer/gate.py` imports nothing from the suite but still names `retro-speedlab-ops-run`, `maintainer-ops`, its `/etc` and `/var/lib` paths, the allowed programs and the Dokku app kinds. Next action: move them into the verbs table (`deploy/ops/verbs.toml`) or the gate's own config, read once and validated, so `gate.py` holds no RetroSpeedLab constant; the app kind stays Dokku.
3. (owner) **Publish `ops-gate`:** a new repo with `gate.py`, the approval signing from `backend/maintainer/ops.py`, the sudoers generator and a RetroSpeedLab verbs table as the example; MIT; PyPI. Then replace this item with a step: the suite depends on `ops-gate` and deletes its copy.
4. **Experimentation core apart from Spark:** switchback assignment (`backend/engagement/assignment.py`), the portfolio and power planner (`lake/engagement/plan.py`), SRM-gated judging (`lake/engagement/analysis.py`), Thompson allocation (`runner/allocation.py`, `lake/bandit/`) and the deploy-impact test (`lake/experiments/sequential.py`). Next action: split each into a pure function on plain Python data, with the Spark and SQL reading left in the suite, so the pure part can move into `experimentation-toolkit` unchanged.
5. (owner) **Update `experimentation-toolkit`:** add the pure functions of step 4 with RetroSpeedLab examples and release a new version. Then replace this item with a step: the suite pins that version and deletes its copies.
6. (owner) **Ship Ask me anything, the Oracle:** built locally, nothing pushed or deployed. The suite pins `agentic-data-analyst==0.4.0` from PyPI. It has the nightly `ask-export` job (`lake/ask/`, a DuckDB snapshot of games, runs, records, highscores without names, Twitch and YouTube numbers, and a full-text index of the docs pages, uploaded to the Garage bucket `retro-speedlab-ask`), the app `retrospeedlab.ask` (`GET /api/challenge`, `POST /api/ask` behind an ALTCHA proof of work, and `oracle.js`, the `<rsl-oracle>` element from `web/ask/`) and the Dokku folder `deploy/ask/`. The website and the docs load `https://ask.retrospeedlab.com/oracle.js` (their CSP allows it); ask.retrospeedlab.com shows the same Oracle as a page. Answered questions go to the backend's `POST /live/oracle` with `ORACLE_FEED_KEY`, and the stream shows them without any name or address. There is no Discord `/ask`. Limits in `ask/costs.py`: 300 characters, 6 model rounds, 3 queries, $0.05 per answer, $2.00 a day, 5 questions an hour per visitor, 15 an hour per network, 20 a minute in all, 500 cached answers for a day. Next actions:
    - Create the Garage bucket `retro-speedlab-ask` next to `lake-keys.sh`: the lakehouse key may write to it, a new key for the ask app may only read it.
    - Create the Dokku app `retro-speedlab-ask` on the web server with persistent storage mounted at `/state` (the snapshots and the daily budget), the domain ask.retrospeedlab.com with its DNS record and certificate, and `dokku config:set` for `ASK_MODEL=claude-haiku-4-5` and `TRUSTED_PROXY_IPS`.
    - Add the vault items `ASK_ANTHROPIC_API_KEY` (a key of its own, in an Anthropic workspace with a monthly spend limit), `ASK_ALTCHA_KEY` (a random secret only the ask app knows; it signs the proof-of-work challenges), `ORACLE_FEED_KEY` (a random secret shared by the backend and the ask app), and `LAKE_ACCESS_KEY_ID@retro-speedlab-ask` and `LAKE_SECRET_ACCESS_KEY@retro-speedlab-ask` (the read-only key). Drop `ASK_DISCORD_KEY` if it was ever stored. Without `ORACLE_FEED_KEY` the backend starts with the stream's Oracle off.
    - Run `ask-export` once in Airflow before the first deploy: the app does not start without a snapshot.
    - Deploy the ask app before or with www and the docs: their pages load `oracle.js` from it, and until it is up they only lose the jar.
    - Report to the analyst: `connect()` on a path that DuckDB already opened in the same process fails with "Cannot change configuration option enable_external_access", because DuckDB caches one instance per path. The suite works around it by giving every downloaded snapshot its own file name.
7. **Delta quality gate apart from the lake:** `lake/quality/gate.py` writes report and failure tables and raises before a Delta write. Next action: make its table names and the write target parameters, so it can move into `spark-data-quality` as its Delta integration.
8. (owner) **Update `spark-data-quality`:** add the Delta gate of step 7 and release it. Then replace this item with a step: the suite pins that version and deletes its gate.
9. **Plan runner apart from the maintainer:** `maintainer/plans.py` hardcodes `SUITE`, the Kanso path and the backend's `/autonomy/switch`. Next action: pass the repository, the skill path and the hold check in, so the runner works for any repository with Kanso plans.
10. (owner) **Publish the maintainer:** the Discord inbox, plan runner, Claude and Codex cross-review, CI-gated merges and usage-limit pauses as one harness (repo name to choose, next to `kanso`), with the RetroSpeedLab setup as its example; vendored third-party skills keep their own licences. Then replace this item with the steps that move the suite onto the package.
11. (owner) **Lakehouse template:** a template repo of the outbox, Kafka, Spark Structured Streaming, Delta, Airflow 3 and Grafana stack on Dokku, with three RetroSpeedLab sources as the example; it can replace a pin.

## Open

- The engine and the TAS search (`engine/`, `search/`) would make a strong reinforcement-learning showcase, but they are the largest effort and the furthest from the consultancy's offer; revisit after step 11.
- The Dokku autodeploy kit and the Claude Code transcript tracer (`search/lab/transcript.py`, `tracing.py`) are smaller candidates; the tracer can ship with the maintainer.

## Risks

- **Leaks:** every extracted repo is scanned with `gitleaks` and read for internals before it goes public: maintainer and deploy email addresses, app names, host aliases and the secret inventory in `deploy/autodeploy/secrets.yaml`.
- **The maintainer changing an external package:** once the maintainer itself is a package, fixes to it leave the suite; until the harness's repo accepts the maintainer's pull requests, those fixes are the owner's.

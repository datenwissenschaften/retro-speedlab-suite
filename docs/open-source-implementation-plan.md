# Open source: implementation plan

The profile github.com/datenwissenschaften tells one story: **AI agents running a product**, with RetroSpeedLab as the proof. Every pinned repo is a part the suite uses, so its README can point at the running studio. The owner's sessions build and publish these repos. The maintainer pushes only to the suite, so every step here is tagged `(owner)`; once a package is published, the step that moves the suite onto it is the owner's too, and the suite's copy is deleted in that change.

## Decisions (owner, 2026-12-03)

1. **Audience:** engineers and data teams, and the owner's articles and talks; each repo is the demo behind a story.
2. **Used by the suite:** every pinned repo is used by the RetroSpeedLab suite, and every example, README and test in it uses RetroSpeedLab.
3. **Pins:** `retro-speedlab-suite`, `kanso`, the maintainer harness, `experimentation-toolkit`, `ops-gate`, `agentic-data-analyst`.
4. **Agentic A/B lives in `experimentation-toolkit`:** the statistics stay the core; an agent layer (MCP server and Claude Code skills) writes challengers, plans and decides tests, ships winners, removes losers from the code and explains results.
5. **The plan runner lives in `kanso`:** Kanso writes the plans and runs them, step by step through pull requests; the maintainer uses it.
6. **Forms:** Python libraries on PyPI, Claude Code plugins and skills, MCP servers, templates.
7. **Unused repos are archived:** `spark-asammdf`. `spark-data-quality` stays public and pinned in the suite, but not on the profile.
8. **Existing repos** get concise, professional READMEs that show the business value first.

## Steps

1. (owner) **ops-gate:** signed, single-use approvals and a verb allowlist for an agent's root commands, with the sudoers drop-in generated from the same table and signed table updates. Next action: finish the repo in `Products/ops-gate` (tests, README with the RetroSpeedLab table, CI, PyPI release), then the suite installs the package on its servers (`deploy/ops/setup.sh`) and the backend signs with `ops_gate.approval`; `maintainer/gate.py` and `maintainer/updater.py` go.
2. (owner) **Plan runner in kanso:** `kanso run` works `docs/*-implementation-plan.md` step by step through pull requests (`maintainer/plans.py` without the suite's constants). Then the maintainer uses it and its copy goes.
3. (owner) **Maintainer harness:** the Discord inbox, Claude and Codex cross-review, CI-gated merges, usage-limit pauses and the owner paths as one package and Claude Code plugin, with the RetroSpeedLab setup as its example. Then the suite's maintainer runs on it.
4. (owner) **Agentic A/B in experimentation-toolkit:** switchback assignment, the portfolio and power planner, SRM-gated judging, Thompson allocation and the deploy-impact test, then the agent layer of decision 4. Then the suite pins the release and deletes its copies.
5. (owner) **agentic-data-analyst in the suite:** players and viewers ask the lake on docs.retrospeedlab.com; the analyst reads the gold tables the backend already serves.
6. (owner) **Profile:** pin the six repos, archive `spark-asammdf`, rewrite the org profile README around the lead story, and make every pinned README concise with the business value first.
7. (owner) **Knotbase** (once it is open source): the chat on www.retrospeedlab.com and docs.retrospeedlab.com, grounded in both sites. It lives in its own `knotbase-io` organisation, so it is not a profile pin. Before it goes public, remove the chat export in its repository root.

## Open

- A lakehouse template (outbox, Kafka, Spark Structured Streaming, Delta, Airflow 3, Grafana on Dokku) and the Delta quality gate for `spark-data-quality` would show the data platform side; not pinned.
- The engine and the TAS search would make a reinforcement-learning showcase; the largest effort and the furthest from the lead story.

## Risks

- **Leaks:** every repo is scanned with `gitleaks` and read for internals before it goes public: maintainer and deploy email addresses, host aliases and the secret inventory in `deploy/autodeploy/secrets.yaml`.
- **The maintainer changing its own packages:** once the harness and the runner are packages, fixes to them leave the suite; until their repos accept the maintainer's pull requests, those fixes are the owner's.

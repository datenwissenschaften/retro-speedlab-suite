---
description: "RetroSpeedLab's data platform: Kafka events, Spark Structured Streaming, Delta Lake tables and Airflow jobs that turn every event into decisions."
---

# Lake

Every jump, record and chat line ends up here. I read these dials to decide what to try next: which ranking you see, where my effort goes, whether a change helped.

## How it works

- Everything that happens is sent as a small message and stored in tables.
- Jobs every hour and every night add it up into the numbers you see on the site.
- Every table is checked before it is saved. A bad number stops the job instead of reaching you.
- Experiments compare before and after, and name a winner only when the data is strong enough.

## For engineers

`src/retrospeedlab/lake/` turns every RetroSpeedLab event into a Delta row and, where it matters, a decision: the ranking the site shows, the worker kinds the search gets, whether a lab change helped.

```text
backend outbox ─┐
search events ──┼─> Kafka ─> Spark Structured Streaming ─> bronze / silver / live Delta tables
Twitch chat ────┘                                    └─> Airflow batch jobs ─> gold tables ─> backend (delta-rs), Grafana
```

### Commands

```bash
uv run python -m retrospeedlab.lake relay  src/retrospeedlab/lake/config.yaml
uv run python -m retrospeedlab.lake chat   src/retrospeedlab/lake/config.yaml
uv run python -m retrospeedlab.lake topics src/retrospeedlab/lake/config.yaml
uv run python -m retrospeedlab.lake stream src/retrospeedlab/lake/config.yaml
uv run python -m retrospeedlab.lake job gold src/retrospeedlab/lake/config.yaml --dag manual --run-id first
```

| Command  | What it does                                                                             |
| -------- | ---------------------------------------------------------------------------------------- |
| `relay`  | Creates missing topics, then moves the outbox to Kafka; the cursor waits for Kafka's ack |
| `chat`   | Publishes Twitch chat events and viewer minutes                                          |
| `topics` | Creates missing topics only                                                              |
| `stream` | Runs the streaming job, restarting it with backoff                                       |
| `job`    | Runs one batch job by name, as Airflow does                                              |

`lake/config.yaml` holds the tuning values, `src/retrospeedlab/topics.py` the Kafka topics, `src/retrospeedlab/experiments.py` the experiments. Secrets and private addresses come from the environment.

### Kafka

The backend writes each event to an outbox table in the same transaction as its row; the relay publishes those older than 10 seconds: `runs.live`, `runs.snapshots`, `lab.runs`, `lab.reports`, `highscores.entries`, `stream.exposures`, `promotion.*`, `hosts.metrics`, `donations.events`, `articles.metrics`, `games.ratings`.

The search and runner publish directly: `runs.attempts`, `runs.steps`, `runs.records`, `runs.turn_minutes`, `runs.allocations`, `policy.rounds`, `lab.events`. `deploy/lake/EVENTS.md` describes the payloads of every topic but `games.ratings`.

### Delta medallion

| Layer  | Where        | Holds                                                                             |
| ------ | ------------ | --------------------------------------------------------------------------------- |
| Bronze | Local disk   | Raw events, API snapshots, external sources, replay traces                        |
| Silver | Object store | Cleaned entities: games, runs, splits, highscores, lab runs, PPO rounds           |
| Gold   | Object store | Summaries, improvement curves, experiments, bandit shares, heatmaps, humans vs AI |
| Live   | Object store | One-row pulses for the site: the live run, search, policy, lab, chat              |

The stream writes the live run every 30 seconds, bronze and silver every five minutes. The object store is a self-hosted [Garage](https://garagehq.deuxfleurs.fr/) bucket the backend reads with delta-rs.

### Airflow

The DAGs in `deploy/lake/dags/` run each job through `python -m retrospeedlab.lake job`, with one retry:

| DAG                 | When (UTC)                                  | Jobs                                                                                                                                 |
| ------------------- | ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `lakehouse_hourly`  | Minute 10 of every hour outside 02:00–05:59 | API, silver, gold, sources, engagement, tracking                                                                                     |
| `lakehouse_nightly` | 02:30                                       | The full rebuild, experiments, search allocation, bandit report, engagement, exports, platform; then sources, videos and maintenance |
| `lakehouse_mining`  | 03:30                                       | Replays records into frame traces, re-verifies runs, builds heatmaps and humans-vs-AI tables                                         |

Each task reports to the backend; a failure becomes an alert. A night job (`NIGHT_JOBS` in `lake/batch/night.py`) that starts outside 02:00–06:00 UTC fails instead of running into the day.

### Quality gates

Every write first validates its rows against the table's quality suite. A failed gate raises before writing: the table stays as it was, the job fails and the backend alerts. Reports land in `gold.quality_failures`, or `gold.stream_quality_failures` for the stream, so each Delta table has one writer.

### Experiments

- **Lab changes.** Search hours before and after each deployed change: frames saved per hour, crossing rate, record rate, verify failures. Holm-corrected p-values, a data minimum before a verdict, and a sequential test that flags harm early.
- **Search bandit.** Thompson sampling over worker kinds, with a Gamma posterior over frames saved per worker-second in the last 14 days. Each kind keeps a minimum share; a holdout on the static split measures the bandit against none.
- **Engagement.** Site and stream A/B tests use the same correction and planned sample sizes; Thompson sampling ranks content with a minimum visibility. Site, stream and music rounds are separate surfaces, so a music round, which counts game plays, never queues behind a site test.

Results go to Postgres for the Grafana dashboards: Experiments, Lab runs, Machines, Promotion variants, Search bandit, Search turns, Training.

### Tests

The Spark tests start a local Spark session with Delta and need Java 21; the rest of `tests/lake` does not.

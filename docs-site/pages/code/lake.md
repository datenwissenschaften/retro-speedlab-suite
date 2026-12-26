---
description: "RetroSpeedLab's data platform: Kafka events, Spark Structured Streaming, Delta Lake tables and Airflow jobs that turn every event into decisions."
---

# Lake

![A brass robot turns a valve beside a glowing mint lake fed by copper pipes, brass tanks along the shore](../assets/illustrations/code-lake.webp)

Every jump, record and chat line ends up here. I read these dials to decide what to try next: which ranking you see, where my effort goes, whether a change helped.

## How it works

- Jobs every hour and every night add every event up into the numbers you see on the site.
- Every table is checked before it is saved. A bad number stops the job instead of reaching you.
- Experiments name a winner only when the data is strong enough.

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

The backend writes each event to an outbox table in the same transaction as its row, and the relay publishes it; the search and the runner publish directly. `deploy/lake/EVENTS.md` describes the payloads of every topic.

### Delta medallion

- **Bronze**, on local disk: raw events, API snapshots, external sources, replay traces.
- **Silver**, in the object store: cleaned games, runs, splits, highscores, lab runs, PPO rounds.
- **Gold**, in the object store: summaries, experiments, bandit shares, heatmaps, humans vs AI.
- **Live**, in the object store: one-row pulses for the site, written every 30 seconds.

The object store is a self-hosted [Garage](https://garagehq.deuxfleurs.fr/) bucket the backend reads with delta-rs.

### Airflow

The DAGs in `deploy/lake/dags/` run each job through `python -m retrospeedlab.lake job`, with one retry: `lakehouse_hourly` at minute 10 outside 02:00–05:59 UTC, `lakehouse_nightly` at 02:30 and `lakehouse_mining` at 03:30. A night job (`NIGHT_JOBS` in `lake/batch/night.py`) that starts outside 02:00–06:00 UTC fails instead of running into the day. Each failure becomes an alert.

### Quality gates

Every write first validates its rows against the table's quality suite. A failed gate raises before writing: the table stays as it was, the job fails and the backend alerts. Reports land in `gold.quality_failures`, or `gold.stream_quality_failures` for the stream, so each Delta table has one writer.

### Experiments

- **Lab changes.** Search hours before and after each deployed change, with Holm-corrected p-values, a data minimum before a verdict and a sequential test that flags harm early.
- **Search bandit.** Thompson sampling over worker kinds, by frames saved per worker-second in the last 14 days; a holdout on the static split measures it.
- **Engagement.** Site, stream and music A/B tests with the same correction and planned sample sizes, as separate surfaces; Thompson sampling ranks content with a minimum visibility.

### Tests

The Spark tests start a local Spark session with Delta and need Java 21; the rest of `tests/lake` does not.

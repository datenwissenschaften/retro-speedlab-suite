---
description: "RetroSpeedLab's lakehouse analytics: how events flow through Kafka, Spark and Airflow into Delta tables, and the live experiments that steer the AI."
render_macros: true
hide:
  - navigation
  - toc
---

# Analytics

Every number on the website comes from our own lakehouse. Events stream through Kafka into Apache Spark, Airflow runs the batch jobs, and the experiments below decide what the lab, the stream and the posts do next. The figures come from the API, read again every hour.

{{ analytics_tiles() }}

## The road of an event

| Step | Server            | Part            | What it does                                      |
| ---- | ----------------- | --------------- | ------------------------------------------------- |
| 1    | Mado, web server  | API             | Records every run, record, lab run and highscore  |
| 2    | Kura, data server | Relay and Kafka | Forwards new events every second, one stream each |
| 3    | Kura, data server | Spark Streaming | The live run every 30 s, the rest every 5 minutes |
| 4    | Kura, data server | Airflow + Spark | Public sources hourly, full rebuild nightly       |
| 5    | Kura, data server | Raw history     | Every event as it arrived, kept 12 months         |
| 6    | Kura, data server | Delta Lake      | Cleaned tables and answers on S3 storage          |
| 7    | Mado, web server  | API and website | Read the lake, cached for seconds                 |

## The lake

Rows and storage per layer, measured hourly.

{{ analytics_table("lake-layers") }}

## The live stream

{{ analytics_table("stream") }}

## Batch runs

Hourly, and in full every night, when the tables are also compacted.

{{ analytics_table("dag-runs") }}

## Sources

Public, aggregated numbers only, loaded every hour.

{{ analytics_table("source-ingests") }}

{{ analytics_table("source-numbers") }}

## Experiments

### The search bandit

Thompson sampling gives each game's search workers to the kinds that save the most frames per worker-second. A fifth of the turns keep the static split as the holdout.

{{ analytics_table("bandit") }}

### Lab changes

Each shipped lab change compares the searched hours before and after it. A change counts as better or worse only when the 95 % interval excludes zero and the adjusted p-value (Holm) is at most 0.05.

{{ analytics_table("lab-experiments") }}

### Stream and website tests

A/B tests and holdouts on the stream and the website, judged on viewers, chat, followers and clicks.

{{ analytics_table("engagement") }}

Each night every test is sized to the real audience; tests that can decide within four weeks run, the rest wait their turn.

{{ analytics_table("experiment-plan") }}

### Promotion

Every Bluesky post draws a hook, a length, its media, hashtags and a call to action; a bandit favours the choices whose posts draw the most engagement a day later.

{{ analytics_table("promotion-dimensions") }}

Reach per dollar of drafting cost, per channel and variant, with its interval.

{{ analytics_table("shorts-variants") }}

## Supporters

Every Ko-fi coffee and monthly supporter reaches the lake through the same event stream. [Support the lab on Ko-fi](https://ko-fi.com/retrospeedlab).

{{ analytics_table("supporters") }}

## The agents

Every warning and error takes the same path, and the agents close the loop on their own:

1. **A signal fires**: a rule trips, a monitor goes down, CI turns red or an app throws.
2. **One issue in Bugsink**, so a repeat adds an event instead of a new alert.
3. **A thread of the maintainer** with a plain summary for the work; an outage is posted in the owner's Discord channel at once.
4. **An agent fixes it**: reproduces the fault, fixes it, runs the checks and opens a pull request.
5. **Review and CI**: a second agent reviews, CI checks, and the pull request merges.
6. **The autodeploy ships it** one app at a time, and the alert resolves.

{{ analytics_table("agent-numbers") }}

### Lab runs

Every traced lab run, newest first. Tokens are those the model read and wrote outside the prompt cache.

{{ analytics_table("lab-traces") }}

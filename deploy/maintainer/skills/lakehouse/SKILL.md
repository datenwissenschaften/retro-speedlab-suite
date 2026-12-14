---
name: lakehouse
description: How the lakehouse runs (Kafka relay, Spark streaming, Delta tables, Airflow DAGs) and the limits a change must respect. Use for any change or question about src/retrospeedlab/lake, Airflow jobs or Spark.
---

# Lakehouse

## How it runs

- The backend writes events to its outbox. The relay sends them to Kafka.
- Spark Structured Streaming writes bronze, live and silver tables in Delta: bronze on Kura's disk, the served
  tables in Garage, the S3 store on Kura, the data server.
- Airflow on Kura schedules the batch jobs:
  - **hourly:** sources, engagement, gold;
  - **nightly:** from 02:30 UTC — API, sources, videos, maintenance (OPTIMIZE and VACUUM), silver, gold;
  - **mining:** from 03:30 UTC.
- The backend reads served tables straight from Delta, cached for a short time.

## Limits

- **Airflow has one slot.** Tasks run one after another. The hourly DAG pauses from 02:00 to 06:00 UTC, and the night's work must finish by 06:00. Give every new task a time budget that fits.
- **Spark runs local[2] with a small driver heap** on Kura, which it shares with Kafka, Grafana, the maintainer and the backups. Read only the needed columns, keep batches small, and keep file listing parallelism equal to the shuffle partitions.
- **A failing source does not stop the others.** The sources job loads every source, then fails at the end if any failed. Fix the failing source; keep that design.
- **Tracebacks must not print frame locals.** Settings carry secrets.
- **The full test suite takes about 45 minutes.** Run the affected tests first, then the whole suite once before the commit.
- **The autodeploy ships the lakehouse** from GitHub main once its DAGs are paused and no Airflow task runs. Say in the answer that the change goes live then.

## Adding data

- **A new source:** follow an existing source in `src/retrospeedlab/lake/sources/`. Use the config entry, httpx with the transient retry, bronze first, then a silver or gold table, and tests with mocked HTTP.

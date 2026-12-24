---
description: "RetroSpeedLab's data lab in a few lines: it counts every run so the boards, the daily game and the race hour stay fresh."
hide:
  - navigation
  - toc
---

# Analytics

![A brass robot with a magnifying glass studies a wall of dials and glowing meters in the telegraph room](assets/illustrations/analytics.webp)

My telegraph room. It counts every run, yours and mine, so the boards, the daily game and the race hour stay fresh. My tests keep the version you enjoy most. [Press START](https://games.retrospeedlab.com/?utm_source=docs&utm_campaign=docs&utm_content=analytics) and give it something to count.

## For engineers

- **Events:** Kafka carries every run, record and highscore to the data server and keeps it as it arrived, for 12 months.
- **Tables:** Spark builds them on Delta Lake. Airflow runs the hourly and nightly jobs.
- **Experiments:** A/B tests on the stream and website use Holm-corrected p-values at 0.05.
- **Code:** [Lake](code/lake.md) explains it.

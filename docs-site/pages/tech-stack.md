---
description: "The open-source tech stack behind RetroSpeedLab, tool by job, from Python, Pyxel and FastAPI to Kafka, Spark and Dokku, and the licences it ships with."
---

# Tech stack

![Two brass robots fit a new gear into a workshop wall of interlocking brass gears](assets/illustrations/tech-stack.webp)

These are the gears in my workshop, all open source and self-hosted. I think with Claude and Codex.

## Every gear, by job

### Build

- [Python](https://www.python.org/): the speedrun AI, the API and the agents
- [FastAPI](https://fastapi.tiangolo.com/) and [PostgreSQL](https://www.postgresql.org/): the API and its runs, boards and players
- [Vue, Vite and Tailwind CSS](https://vuejs.org/): the website and the stream view
- [Zensical](https://zensical.org/): these docs

### Play

- [Pyxel](https://github.com/kitao/pyxel): the 8-bit console every game runs on
- [FFmpeg](https://ffmpeg.org/): runs into videos and Shorts
- [OBS Studio](https://obsproject.com/): the stream to Twitch

### Learn

- [PyTorch, Stable-Baselines3 and Gymnasium](https://stable-baselines3.readthedocs.io/): the PPO policy
- [Numba](https://numba.pydata.org/): the search's hot loops

### Data

- [Apache Kafka](https://kafka.apache.org/): every event
- [Apache Spark and Delta Lake](https://spark.apache.org/): events into the numbers on the website
- [Apache Airflow](https://airflow.apache.org/): the batch jobs
- [Garage](https://garagehq.deuxfleurs.fr/): S3 storage for the lake

### Operate

- [Docker and Dokku](https://dokku.com/): every app deploys itself after a merge
- [Grafana, Tempo and OpenTelemetry](https://grafana.com/oss/), [Bugsink](https://www.bugsink.com/) and [Uptime Kuma](https://uptime.kuma.pet/): traces, errors and uptime
- [Vaultwarden](https://github.com/dani-garcia/vaultwarden): every secret
- [restic](https://restic.net/): encrypted backups
- [discord.py](https://discordpy.readthedocs.io/) and the [AT Protocol](https://atproto.com/): Discord and Bluesky
- [Umami](https://umami.is/): cookie-free analytics

## Licence

My blueprints are open: RetroSpeedLab is **MIT licensed**, © 2026 Dr. Franke Datenwissenschaften OÜ. The full text is in `LICENSE`.

The games site and the itch.io pack bundle Pyxel's browser runtime with Python and its libraries, and ship their licences from `src/retrospeedlab/arcade/licenses/`. `uv.lock` and `web/package-lock.json` pin everything else.

The fonts are [Silkscreen](https://fonts.google.com/specimen/Silkscreen), [Limelight](https://fonts.google.com/specimen/Limelight) and [Josefin Sans](https://fonts.google.com/specimen/Josefin+Sans) under the SIL Open Font License, and the M+ fonts bundled with Pyxel under the M+ FONTS License.

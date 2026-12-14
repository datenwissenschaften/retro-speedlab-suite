---
description: "The self-hosted open-source tech stack behind RetroSpeedLab, tool by role, from Python, FastAPI and Vue to Kafka, Spark and Dokku, with live numbers."
render_macros: true
---

# Tech stack

RetroSpeedLab runs on self-hosted open source on three own servers: Mado (窓, window), the web server; Kura (蔵, storehouse), the data server; and Kamado (竈, hearth), a GPU desktop from 2017 that runs the search. The agents run on Claude and Codex, a rented OBS host broadcasts the stream, and Discord, Twitch, YouTube, Bluesky, itch.io and GitHub are external platforms. Everything in this repository is MIT licensed.

## The tools, by role

### Build

- [Python](https://www.python.org/): The speedrun AI, the API and the agents
- [FastAPI](https://fastapi.tiangolo.com/): The API behind the site, stream and boards
- [PostgreSQL](https://www.postgresql.org/): Runs, boards, players and agent sessions
- [Vue, Vite and Tailwind CSS](https://vuejs.org/): The website and the stream overlay
- [Zensical](https://zensical.org/): These docs, with their hourly numbers

### Play

- [Pyxel](https://github.com/kitao/pyxel): The 8-bit console every game runs on
- [FFmpeg](https://ffmpeg.org/): Turns runs into videos and Shorts
- [OBS Studio](https://obsproject.com/): Broadcasts the stream to Twitch

### Learn

- [PyTorch, Stable-Baselines3 and Gymnasium](https://stable-baselines3.readthedocs.io/): The PPO policy that trains on the GPU
- [Numba](https://numba.pydata.org/): Compiles the search’s hot loops
- [Claude and Codex](https://www.anthropic.com/claude): The agents that build, fix and promote

### Data

- [Apache Kafka](https://kafka.apache.org/): Carries every event to the data platform
- [Apache Spark and Delta Lake](https://spark.apache.org/): Turns events into the numbers on the website
- [Apache Airflow](https://airflow.apache.org/): Schedules the batch jobs
- [Garage](https://garagehq.deuxfleurs.fr/): S3 storage for the lake

### Operate

- [Docker and Dokku](https://dokku.com/): Every app deploys itself after a merge
- [Grafana, Tempo and OpenTelemetry](https://grafana.com/oss/): Traces and dashboards for agents, search and training
- [Bugsink](https://www.bugsink.com/): Error tracking, where every alert starts
- [Uptime Kuma](https://uptime.kuma.pet/): Uptime monitors for every service
- [Vaultwarden](https://github.com/dani-garcia/vaultwarden): Every secret, self-hosted
- [restic](https://restic.net/): Encrypted nightly backups, restore-tested monthly
- [discord.py](https://discordpy.readthedocs.io/): The community's records, releases, challenges and recaps

### Grow

- [Umami](https://umami.is/): Cookie-free analytics for the sites and games
- [AT Protocol](https://atproto.com/): Bluesky posts that publish themselves

## The suite, live

One repository, `retro-speedlab-suite`, holds every part: the console, the games, the speedrun AI, the API, the website, the stream, the data platform and the maintainer. These numbers come from the API, read every hour: the backend's own counters and the lake's latest reading of each source (`gold.source_numbers`).

{{ tech_stack_numbers() }}

[Analytics](analytics.md) shows how these numbers are made.

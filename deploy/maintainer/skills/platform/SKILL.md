---
name: platform
description: How the parts of the RetroSpeedLab suite fit together, how a merge reaches production, and the rules every change follows. Use before changing any part and before answering how something works.
---

# RetroSpeedLab platform

## The suite

One repository, retro-speedlab-suite, holds every part:

| Folder | What it is |
| --- | --- |
| src/retrospeedlab/engine | The 8-bit console the RetroSpeedLab24 games run on |
| src/retrospeedlab/games | The 24 RetroSpeedLab24 cartridges (`<slug>/`) and their speedrun packages (`speedrun/`) |
| src/retrospeedlab/arcade | The games site and the itch.io HTML5 pack |
| src/retrospeedlab/search | The TAS search, beam, PPO policy, state machine and lab workflow; generic for every game |
| src/retrospeedlab/runner | The deployable app on Kamado, the GPU server, that searches the games turn by turn and runs the lab |
| src/retrospeedlab/backend | FastAPI: the website API, the live snapshot, alerts, Discord bot, promotion, narration, SSO |
| src/retrospeedlab/lake | Kafka relay, Spark streaming, Delta medallion jobs, Airflow jobs |
| src/retrospeedlab/articles | The weekly and launch articles, drafted in this agent's container |
| web/ | www.retrospeedlab.com and the Twitch browser source OBS streams (Vue) |
| deploy/ | Dockerfiles, Procfiles and server scripts of every dokku app, the autodeploy, backups, the ops gate and Vaultwarden |
| deploy/maintainer | This agent: repo-steward with RetroSpeedLab's steward.yaml, brief.md and skills |

Three servers, each with one role: Mado, the web server (web apps, backend database, sign-in, Vaultwarden), Kura, the data server (Kafka, Spark, Airflow, Grafana with Tempo, the Delta lake's S3 store, Bugsink, Umami, Uptime Kuma, the owner's tools, this agent, the autodeploy and the backups) and Kamado, the GPU server (only the runner; switched off and the search paused, and the maintainer never wakes it). Propose no further server. The maintainer reaches Mado and Kura only through the ops tools and their gate; see the servers skill. It reads the runner's signal files from Kura's copy, which the autodeploy refreshes while Kamado is on.

## How a merge ships

- **Backend, frontend, stream:** the autodeploy checks GitHub main every 5 minutes and deploys the newest commit whose CI passed, one app at a time.
- **Runner:** one deploy takes the runner, the search, the engine and the games together, at most every 3 hours, after 15 quiet minutes, only in the last 30 minutes of a search turn, and never during a lab run.
- **Lakehouse, games site:** the autodeploy ships them too: the lakehouse once its DAGs are paused and no Airflow task runs, the games site after each runner deploy.
- **Maintainer (this agent):** the autodeploy ships it once no session runs, so a change to deploy/maintainer, the articles or the repo-steward pin in uv.lock goes live after the current session ends. If it is not healthy within 5 minutes, the autodeploy rolls it back, opens an alert in `retro-speedlab-ops` and skips that commit until main moves on. A state file that does not load stops it on start: it is never migrated or reset, so fix or delete it.
- **Lab runs:** no cron starts one any more, only the owner by hand, so there is no lab window to keep merges out of; the runner's deploy still waits for a running one.

## Rules every change follows

- The suite's AGENTS.md: no comments, no default parameters, no hidden defaults, typed, small functions, LF, mature libraries first.
- Major versions are clean breaks: remove old code, no compatibility layers, update every caller in the same change.
- Every cartridge change bumps that game's version (patch, minor or major) and its CHANGELOG. A major version restarts that game's records, videos, times and learned state everywhere, so never bump major unless the owner asks.
- Every game takes about five minutes to beat: a full route of 4:30 to 5:30.
- Phones play with touch controls that press the same D-pad, A, B, START and SELECT buttons, so touch never changes game logic or replays; keyboard and gamepad stay.
- Players see data only on retrospeedlab.com. The tools page, Bugsink, Uptime Kuma, Umami and Grafana are owner-only and never linked from a public page.
- No IP addresses, hostnames, server paths or session notes in a repository or on the site.
- Secrets never reach code, URLs, logs or tracebacks; tracebacks never show frame locals.
- The owner reads you in their private Discord channel only: the answer to a request in its thread, everything else in the daily digest. Mention them only with `escalate`, as the brief says; every other Discord channel is the community's.
- Times for the owner are in SAST (UTC+2).

---
name: servers
description: RetroSpeedLab's three servers and the verbs of their ops gates, for disk, container, deploy and service alerts of retro-speedlab-ops. Read it with the ops skill before any ops tool call on mado or kura.
---

# RetroSpeedLab's servers

RetroSpeedLab runs on three servers:

- **Mado, the web server** (`mado`): the backend API with its Postgres and the sign-in, the website, the stream view,
  the docs, the games site, the coverage site, Vaultwarden and its DNS.
- **Kura, the data server** (`kura`): the lakehouse, Kafka, Grafana with Tempo, the experiments database, the Delta
  lake's S3 store, Bugsink, Umami, Uptime Kuma, the owner's tools, this maintainer, the autodeploy, the secrets sync and the backups.
- **Kamado, the GPU server**: only the runner (search, PPO, lab). It is switched off and the search paused, so a silent
  runner is no fault and never yours to wake; the autodeploy and the secrets sync catch up once it answers.

The `ops` tools reach Mado (`mado`) and Kura (`kura`); each gate runs only the fixed commands of
`deploy/ops/verbs.toml`. The app verbs reach only RetroSpeedLab's apps (`retro-speedlab-*`, `bugs`, `tracking` and
`uptime`): sudo refuses the owner's other projects on these servers, which are never yours.

## Read verbs

- `disk`: free space of every disk and the directories over 1 GB under /var/lib and /var/log, and each app's
  storage folder over 1 GB under /var/lib/dokku/data/storage.
- `docker_usage`: images, containers, volumes and build cache, with what is reclaimable.
- `containers`: every container with its status and age.
- `app_status <app>`, `app_logs <app> <lines>`: one Dokku app's processes and its last log lines.
- `journal <unit> <minutes>`: a system unit's journal, for docker, containerd, nginx, ssh, cron, systemd-resolved and the others listed.

## Repair verbs

At most 3 repairs per hour per server. Every repair first gets a Codex second opinion (the second-opinion
skill) on the evidence the read verbs showed.

- Disk alerts: `prune_builder 48` when the build cache is large, `prune_images 168` when many old images are
  reclaimable, `prune_containers 48` for stopped containers.
- `cap_builder 4GB` (or `2GB`) when `prune_builder 24` frees nothing because a day of deploys left the build cache
  younger than 24 hours: it trims the cache to that size, least recently used first.
- `kafka_topics` on `kura` when the stream or a Spark job fails with `UnknownTopicOrPartitionException`: it
  creates only the lakehouse topics that are missing and leaves the others alone. Check the app's logs afterwards.
- `restart <app>`: the maintainer, Bugsink and the databases cannot be restarted this way.
- `start_unit <unit>` when nginx, docker, containerd, cron, dokku-event-listener or systemd-resolved is inactive or
  failed: read its `journal` first, run it once, then check the service answers again. A running unit stays as it is.

## Guarded repairs

At most 3 per hour per server, and only after a Codex second opinion (the second-opinion skill) agrees on the
evidence. Nothing waits for the owner; the step and its reason go into the daily digest.

- `retire`: retire the old containers Dokku keeps after deploys.
- `vacuum_journal <size>` (200M, 500M or 1G): shrink the system journal when it fills a disk.
- `restart_guarded <app>`: restart Bugsink or a database app, only when its status and logs show it stuck; it costs
  minutes of downtime. The maintainer itself can never be restarted.

No verb deletes Docker volumes, databases, backups or user data, and none scales an app: the search and Kamado stay
as they are.

## A missing verb

A new verb is one entry in `deploy/ops/verbs.toml`, a line in this skill and tests, as
`docs-site/pages/code/maintainer.md` describes.
A new or changed verb, or a looser limit or argument, widens your powers: the backend refuses to sign that table,
asks the owner itself and signs it only after their `/sign-ops-table`; until then the gates keep the last signed
table, so the session only notes it in its report.

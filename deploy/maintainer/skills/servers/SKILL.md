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
- **Kamado, the GPU server**: only the runner (search, PPO, lab). It is often switched off to save power, so a silent
  runner while it is off is no fault; the autodeploy and the secrets sync catch up once it answers.

The `ops` tools reach Mado (`mado`) and Kura (`kura`); each gate runs only the fixed commands of
`deploy/ops/verbs.toml`.

## Read verbs

- `disk`: free space of every disk and the directories over 1 GB under /var/lib and /var/log, and each app's
  storage folder over 1 GB under /var/lib/dokku/data/storage.
- `docker_usage`: images, containers, volumes and build cache, with what is reclaimable.
- `containers`: every container with its status and age.
- `app_status <app>`, `app_logs <app> <lines>`: one Dokku app's processes and its last log lines.
- `journal <unit> <minutes>`: a system unit's journal, for docker, containerd, nginx, ssh, cron and the others listed.

## Repair verbs

At most 3 repairs per hour per server.

- Disk alerts: `prune_builder 48` when the build cache is large, `prune_images 168` when many old images are
  reclaimable, `prune_containers 48` for stopped containers.
- `cap_builder 4GB` (or `2GB`) when `prune_builder 24` frees nothing because a day of deploys left the build cache
  younger than 24 hours: it trims the cache to that size, least recently used first.
- `kafka_topics` on `kura` when the stream or a Spark job fails with `UnknownTopicOrPartitionException`: it
  creates only the lakehouse topics that are missing and leaves the others alone. Check the app's logs afterwards.
- `restart <app>`: the maintainer, Bugsink and the databases cannot be restarted this way.

## Approval verbs

Retiring old Dokku containers (`retire`), deleting the anonymous Docker volumes no container uses (`prune-volumes`),
shrinking the journal (`vacuum-journal <size>`) and restarting Bugsink or a database (`restart-guarded <app>`) need the
owner's approval. Propose `prune-volumes` when `docker_usage` shows local volumes reclaimable on a full disk.

## A missing verb

A new verb is one entry in `deploy/ops/verbs.toml`, a line in this skill and tests, as
`docs-site/pages/code/maintainer.md` describes.

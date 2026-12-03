---
name: ops
description: How to diagnose and repair the two servers through the ops tools, for disk, container, deploy and service alerts of retro-speedlab-ops. Use before any ops tool call and whenever an alert is about a server rather than code.
---

# Server operations

The `ops` tools reach Main (`main`) and the Home Lab (`home-lab`) through a gate on each server that runs only the
fixed commands of `deploy/ops/verbs.toml`. Every call and its result appear as one line in the item's thread, and so in
Bugsink. You never see a shell, a key or sudo; a refused call says why.

## Diagnose first

Read before you change anything:

- `disk`: free space of every disk and the directories over 1 GB under /var/lib and /var/log.
- `docker_usage`: images, containers, volumes and build cache, with what is reclaimable.
- `containers`: every container with its status and age.
- `app_status <app>`, `app_logs <app> <lines>`: one Dokku app's processes and its last log lines.
- `journal <unit> <minutes>`: a system unit's journal, for docker, containerd, nginx, ssh, cron and the others listed.

Name the one number that matters (free space, space freed) in the answer; the full numbers go in the report.

## Repair narrowly

At most 3 repairs per hour per server, so pick the one that frees the most for the least risk.

- Disk alerts: prune first. `prune_builder 48` when the build cache is large, `prune_images 168` when many old
  images are reclaimable, `prune_containers 48` for stopped containers. Run `disk` again afterwards and report the
  space freed.
- `kafka_topics` on `home-lab` when the stream or a Spark job fails with `UnknownTopicOrPartitionException`: it
  creates only the lakehouse topics that are missing and leaves the others alone. Check the app's logs afterwards.
- `restart <app>` only when the app's status and logs show it is stuck or crashed and a restart is the fix. Never
  restart blindly, never to "see if it helps". The maintainer, Bugsink and the databases cannot be restarted this way.

## Propose what is destructive

Retiring old Dokku containers (`retire`), shrinking the journal (`vacuum-journal <size>`) and restarting Bugsink or a
database (`restart-guarded <app>`) need the owner. Call `propose_action(host, verb, arguments, reason)` with a reason
that names the evidence, for example "the journal holds 4.1 GB of the 3.9 GB left on /". The owner gets Approve and Deny
on the item's card: Approve runs it once. A step the thread shows as denied never runs: do not propose it again, find
another way or say what is left in the answer.

## A missing verb

When the fix needs a command no verb covers, add the verb to `deploy/ops/verbs.toml` in a pull request to the suite,
with a line in this skill and tests, as `docs-site/pages/code/maintainer.md` describes. The servers only learn it once
the owner approves enabling it on the card after the merge, so say in the answer what the verb will do and leave the
alert open. `gate_table` shows which table a server's gate runs.

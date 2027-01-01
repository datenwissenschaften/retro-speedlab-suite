---
description: "How RetroSpeedLab deploys itself with Dokku: a merge to main ships the backend, website, stream, games site, docs and the lake, and rolls back what breaks."
---

# Deploy

![Three brass boilers joined by copper pipes, a robot turning a valve as packages ride between them](assets/illustrations/deploy.webp)

Merge a change and I ship it myself, full steam. GitHub is the only way in, and each app has one folder in `deploy/`.

## Level 1: Merge to main { #autodeploy }

Every five minutes the autodeploy takes the newest commit on `main` whose tests passed and ships each app whose files changed, one at a time. The file list per app is in `deploy/autodeploy/autodeploy.sh`. An app that falls over after its deploy goes back to the last good version, and the alarm rings.

New game versions reach itch.io on their own: when the release notes change, I build the pack, upload it and tag the release.
To ship a changed notice or menu without a new version, run Release by hand with `republish`: it pushes the pack under the last version and tags nothing.

## Level 2: Update the autodeploy

The autodeploy does not update itself. Run from WSL:

```bash
deploy/autodeploy/setup.sh   # after autodeploy.sh, secrets.py or secrets.yaml changed
```

## Level 3: Set up a server

Each setup script in `deploy/` runs once from a workstation. It reads server names, folders and accounts from the environment and stops on any that is missing, so nothing private sits in this repository. The SSH aliases are `MAIN_SERVER` and `dokku` for the web server, `DATA_SERVER` and `DATA_DOKKU` for the data server, `RUNNER_SERVER` and `RUNNER_DOKKU` for the GPU server.

```bash
deploy/hosts/setup.sh <ssh-alias> <label>   # one server's status report, every minute
deploy/hardening/setup.sh <server>          # firewall and ban rules
deploy/errors/setup.sh <server>...          # my error pages, put back after every Dokku update
```

## The GPU server { #kamado }

The search runs on Kamado, my GPU server, which gives the data server Dokku and nothing else, over WireGuard:

- The autodeploy reads the runner's signal files out of its container with `dokku enter`, or a one-off `dokku run` while it is stopped.
- The runner builds offline from the wheelhouse, a folder of packages on the data server. Whenever `uv.lock`, the lake's Java or Spark jars or the Claude Code pin change, the autodeploy runs `deploy/wheelhouse.sh` there first: it downloads only what is missing and deletes nothing. A failed download holds the runner build and is logged in `wheelhouse.log`; the other apps still ship.
- `deploy/runner/deploy.sh` serves the wheelhouse on the data server's WireGuard address while the runner builds, and gives the runner `KAFKA_BOOTSTRAP` (port 9094) and `TEMPO_OTLP` (port 4318) on that address.
- `deploy/lake/dokku/wireguard-setup.sh` lets only `wg0` and the data server itself reach that address; run it before `kafka-setup.sh` and `grafana-setup.sh`.
- One step stays with the owner, on Kamado: the working folder that `deploy/runner/setup.sh` names.

## Secrets { #secrets }

Every secret lives in Vaultwarden, in the organisation **RetroSpeedLab**. `deploy/autodeploy/secrets.yaml` lists each secret and the apps that get it; the autodeploy copies them to the apps every 15 minutes. A new secret goes into the vault and that file, never into the code.

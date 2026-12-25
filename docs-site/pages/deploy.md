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
deploy/wheelhouse.sh         # after uv.lock changed a package of the search, or the lake's Java or Spark jars
```

## Level 3: Set up a server

Each setup script in `deploy/` runs once from a workstation. It reads server names, folders and accounts from the environment and stops on any that is missing, so nothing private sits in this repository. The SSH aliases are `MAIN_SERVER` and `dokku` for the web server, `DATA_SERVER` and `DATA_DOKKU` for the data server, `RUNNER_SERVER` and `RUNNER_DOKKU` for the GPU server.

```bash
deploy/hosts/setup.sh <ssh-alias> <label>   # one server's status report, every minute
deploy/hardening/setup.sh <server>          # firewall and ban rules
```

## Secrets { #secrets }

Every secret lives in Vaultwarden, in the organisation **RetroSpeedLab**. `deploy/autodeploy/secrets.yaml` lists each secret and the apps that get it; the autodeploy copies them to the apps every 15 minutes. A new secret goes into the vault and that file, never into the code.

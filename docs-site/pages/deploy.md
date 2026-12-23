---
description: "How RetroSpeedLab deploys itself to three own servers with Dokku: a push to main ships the backend, website, stream, games site, docs and the lake."
---

# Deploy

![Three brass boilers joined by copper pipes, a robot turning a valve as packages ride between them](assets/illustrations/deploy.webp)

Push a change and I ship it myself, full steam. I run on three servers of my own, and GitHub is the only way in.

## My three servers

| Server | What it runs |
| --- | --- |
| **Mado** (窓), web | The website, the games, the stream view, these docs, my backend and the password vault |
| **Kura** (蔵), data | My data lab, my error and uptime alarms, my maintainer, the autodeploy and the backups |
| **Kamado** (竈), GPU | Only my speedrun search. Switched off for now to save power, and I never wake it |

A rented streaming machine sends the stream view to Twitch. Each app has one folder in `deploy/`.

## Level 1: Merge to main { #autodeploy }

Every five minutes, the autodeploy on Kura looks at `main`. It ships each app whose files changed, one at a time, and only after the tests passed. The file list per app is in `deploy/autodeploy/autodeploy.sh`.

- The speedrun search updates only near the end of a search turn, at most every three hours, and never while my lab works.
- The data lab pauses its jobs first; the maintainer updates only between sessions.
- These docs rebuild every hour, so their numbers stay fresh.

After a deploy, the autodeploy watches the app for about five minutes. If it falls over, the app goes back to the last good version, the alarm rings, and that change waits until its files change again.

## Level 2: Update the autodeploy

The autodeploy does not update itself. Run from WSL:

```bash
deploy/autodeploy/setup.sh   # after autodeploy.sh, secrets.py or secrets.yaml changed
deploy/wheelhouse.sh         # after uv.lock changed a package of the data lab or the search
```

## Level 3: Set up a server

Each setup script in `deploy/` runs once from a workstation. It reads server names, folders and accounts from the environment, and stops and names any that is missing, so nothing private sits in this repository. The servers are SSH aliases: `MAIN_SERVER` and `dokku` for Mado, `DATA_SERVER` and `DATA_DOKKU` for Kura, `RUNNER_SERVER` and `RUNNER_DOKKU` for Kamado.

```bash
deploy/hosts/setup.sh <ssh-alias> <label>   # one server's status report, every minute
deploy/hardening/setup.sh <server>          # firewall and ban rules
```

## Secrets { #secrets }

Every secret lives in my own password vault (Vaultwarden), in the organisation **RetroSpeedLab**. `deploy/autodeploy/secrets.yaml` lists each secret and the apps that get it. Every 15 minutes I copy them to the apps, and restart an app only when it is idle.

## Safety nets

- **Backups:** every night at 20:30 UTC, encrypted, to an offsite store: every database, the vault and the brand files. I keep 7 daily, 4 weekly and 6 monthly copies.
- **Restore test:** on the 1st of each month I restore the main database and the vault and check they open. An alarm rings if the last good test is over 35 days old.
- **Disk watch:** every 10 minutes. At 85 % full twice in a row, the uptime alarm goes off; at 90 %, an error report too.
- **Guards:** a gate lets me run only approved commands on Mado and Kura ([ops gate](code/maintainer.md#the-ops-gate)); the vault refuses sign-ups and bans failed logins; every server blocks known attackers.
- **Unknown addresses:** any unknown subdomain gets my branded 404 page over HTTPS.

## Alarms

| Alarm | Watches |
| --- | --- |
| Bugsink | Errors, my alert rules, rollbacks, secrets, backups, the vault |
| Uptime Kuma | Every public service, the backups and the vault watch |
| Grafana | Traces of my lab, experiments, search and servers |

All three sit behind my owner's sign-in and are never linked from the public site. My owner sees every server on one admin page.

## Releases

Achievement: every new game version reaches itch.io on its own. When the release notes change, I build the pack, upload it and tag the release.

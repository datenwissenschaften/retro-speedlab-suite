---
description: "How RetroSpeedLab deploys itself to three own servers with Dokku: a push to main ships the backend, website, stream, games site, docs and the lake."
---

# Deploy

RetroSpeedLab runs on three own servers with [Dokku](https://dokku.com/), plus external platforms for the stream and the community. GitHub is the only way in: a push to `main` deploys itself.

## Three servers

| Server                     | Runs                                                                                                                                                                                           |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Mado** (窓), web server  | The backend with its database and the owner's sign-in, the website, the stream view, the games site, the docs, the coverage site, the vault and its DNS                                         |
| **Kura** (蔵), data server | The lakehouse (Kafka, Spark, Airflow), the object store, Grafana, Tempo, the experiments database, Bugsink and Umami (each with its own Dokku Postgres) and Uptime Kuma behind a gate that asks the sign-in on Mado, the owner's tools, the maintainer, the autodeploy, the secrets sync and the backups |
| **Kamado** (竈), GPU server | Only the runner (search, PPO, lab); often switched off to save power                                                                                                                          |

Mado and Kura each run a host metrics collector, a disk watch and an ops gate. Kamado is no monitored host: while it is off, the autodeploy and the secrets sync skip it quietly and catch up once it answers.

A rented OBS host broadcasts the stream view to Twitch.

## Apps

`deploy/` holds the Dokku apps and the server scripts. One folder per app:

| Folder        | App                                                                                                                                     | Server |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------- | ------ |
| `runner/`     | The rotation image with FFmpeg and the Claude Code CLI; `power-on` runs before every deploy; the lab runs only by hand                 | Kamado |
| `backend/`    | `uvicorn retrospeedlab.backend.main:app` with a health check on `/health`                                                               | Mado   |
| `www/`        | The website, built with Node and served by nginx                                                                                        | Mado   |
| `stream/`     | The stream view, served by nginx with an uncached `index.html`                                                                          | Mado   |
| `docs/`       | These docs, built with Zensical and served by nginx; rebuilt hourly for fresh numbers                                                   | Mado   |
| `site/`       | The games site, built by `retrospeedlab.arcade.site` and served by nginx                                                                | Mado   |
| `maintainer/` | repo-steward with its sandbox users; `inbox` with the owner's console and the article board run always, `run`, `article` and `launch` from cron; `console-setup.sh` carries `steward.retrospeedlab.com` from Mado through an ssh tunnel                  | Kura   |
| `ask/`        | Ask me anything: `uvicorn retrospeedlab.ask.main:app` serves the jar's script and the analyst on `/api`, and sends its own address to the website                                         | Mado   |
| `lake/`       | The lakehouse processes (`stream`, `relay`, `chat`, `airflow`), Kafka, Grafana, Tempo, the object store and the host metrics collectors | Kura; a collector on Mado |

The nginx apps send a Content Security Policy, a referrer policy and `nosniff` with every response.

## Autodeploy

`deploy/autodeploy/` runs every five minutes on Kura. It fetches `main` into one mirror of this repository and deploys each app **one at a time**, only when the app's folders changed since its last deploy and only after the commit's CI run passed. The shared Python is `pyproject.toml`, `uv.lock` and the modules directly in `src/retrospeedlab/`.

| App             | Deploys when these change                                                                         | Server |
| --------------- | ------------------------------------------------------------------------------------------------- | ------ |
| Runner          | The shared Python, engine, games, search, runner, `deploy/runner/`                                | Kamado |
| Backend         | The shared Python, engine, games, backend, `deploy/backend/`                                      | Mado   |
| Website         | `web/` with `site/` and `shared/`, `deploy/www/`                                                  | Mado   |
| Stream view     | `web/` with `stream/` and `shared/`, `deploy/stream/`                                             | Mado   |
| Docs            | The shared Python, engine, docs code, `collection.yaml`, `docs-site/`, `deploy/docs/`             | Mado   |
| Games site      | The shared Python, engine, games, arcade, `deploy/site/`                                          | Mado   |
| Lakehouse       | The shared Python, engine, games, search, lake, `deploy/lake/`                                    | Kura   |
| Maintainer      | The shared Python, `src/retrospeedlab/articles/`, `deploy/maintainer/`                            | Kura   |
| Ask me anything | The shared Python, `web/` with `ask/` and `shared/`, ask, the lake's ask transport, `deploy/ask/` | Mado   |

Mado's apps and the maintainer build the pushed commit with the Dockerfile in their `deploy/` folder; the runner and the lakehouse build through their `deploy.sh`. On top:

- The runner deploys only while Kamado answers, in the last 30 minutes of a search turn, never during a lab session, and at most every three hours. A runner that is not running is deployed again at once, still at most every three hours.
- While Kamado answers, each run also copies the runner's small signal files (search logs, routes, records, lab reports) to Kura, where the lakehouse mines the records and the maintainer reads the rest; the archives and videos stay on Kamado.
- The lakehouse pauses its DAGs and waits until no task runs.
- The maintainer deploys only between sessions.
- After every deploy except the runner's, the autodeploy watches the app for up to five minutes. When a container stops or restarts, its public health URL stops answering, or the maintainer stops answering its polls, it rolls back to the last good commit and reports that to Bugsink; a refused commit stays refused until the app's folders change again.
- The docs read the API's numbers when they build, so the autodeploy rebuilds them every hour with a new build argument that skips Docker's cache for that step.
- The coverage site follows the latest green CI run on `main`.

A failed fetch is retried three times; a failed deploy is retried at the next run.

The autodeploy ships the apps, not itself. After a merge that changes them, run from WSL:

- `deploy/autodeploy/setup.sh` when `autodeploy.sh`, `secrets.py` or `secrets.yaml` change: Kura runs installed copies, so a new app or a new secret mapping waits for it.
- `deploy/wheelhouse.sh` when `uv.lock` changes a pin of the `lake` or `runner` extra: the lakehouse and the runner build offline from the wheelhouse copies on Kura and Kamado.

## Secrets

Every secret lives in the self-hosted Vaultwarden, in the organisation **RetroSpeedLab**. Dokku configuration is only the sync target: `deploy/autodeploy/secrets.yaml` names every secret and the apps that get it, and `secrets.py` syncs the values every 15 minutes, restarting an app only when it is idle.

| Secret names                                                                                                                                                                                                                                                                                                                                                                                                         | Apps                                                    |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| `ANTHROPIC_API_KEY`, `BLUESKY_APP_PASSWORD`, `BUGSINK_ALERTS_DSN`, `CHAT_COMMAND_KEY`, `DEVTO_API_KEY`, `DISCORD_CLIENT_SECRET`, `GITHUB_WEBHOOK_SECRET`, `KOFI_VERIFICATION_TOKEN`, `KUMA_WEBHOOK_TOKEN`, `LINKEDIN_CLIENT_SECRET`, `OPENROUTER_API_KEY`, `OPS_SIGNING_KEY`, `PLAYER_SESSION_KEY`, `RESTREAM_CLIENT_SECRET`, `SSO_SECRET`, `STREAM_API_KEY`, `WEBSITE_GITHUB_TOKEN`, `YOUTUBE_UPLOAD_REFRESH_TOKEN` | Backend                                                 |
| `STREAM_ELEMENTS_JWT`, `TWITCH_CLIENT_SECRET`, `UPTIME_URL`, `YOUTUBE_CLIENT_SECRET`, `LAKE_ACCESS_KEY_ID`, `LAKE_SECRET_ACCESS_KEY`                                                                                                                                                                                                                                                                                 | Backend, lakehouse                                      |
| `BUGSINK_API_BASE`, `BUGSINK_API_TOKEN`, `DISCORD_BOT_TOKEN`                                                                                                                                                                                                                                                                                                                                                         | Backend, lakehouse, maintainer                          |
| `CONSOLE_API_KEY` | Backend, maintainer |
| `DISCORD_CLIENT_SECRET`, `CONSOLE_SESSION_SECRET`, `VAPID_PRIVATE_KEY` (the console) | Maintainer |
| `GITHUB_TOKEN`                                                                                                                                                                                                                                                                                                                                                                                                       | Backend, lakehouse, maintainer, runner                  |
| `UPLOAD_API_KEY`                                                                                                                                                                                                                                                                                                                                                                                                     | Backend, lakehouse, maintainer, runner, host collectors |
| `BUGSINK_DSN`                                                                                                                                                                                                                                                                                                                                                                                                        | Backend, maintainer, runner                             |
| `CLAUDE_CODE_OAUTH_TOKEN`                                                                                                                                                                                                                                                                                                                                                                                            | Maintainer, runner                                      |
| `BACKEND_API_KEY` (the value of `UPLOAD_API_KEY`), `BUGSINK_TEAM_ID`                                                                                                                                                                                                                                                                                                    | Maintainer                                              |
| `DISCORD_OWNER_ID`                                                                                                                                                                                                                                                                                                                                                                                                   | Backend, maintainer                                     |
| `UMAMI_PASSWORD`, `AIRFLOW__API_AUTH__JWT_SECRET`, `YOUTUBE_REFRESH_TOKEN`                                                                                                                                                                                                                                                                                                                                           | Lakehouse                                               |
| `GARAGE_RPC_SECRET`                                                                                                                                                                                                                                                                                                                                                                                                  | Object store                                            |
| `ASK_ANTHROPIC_API_KEY`                                                                                                                                                                                                                                                                                                                                                                                              | Ask me anything                                         |
| `ASK_ALTCHA_KEY`                                                                                                                                                                                                                                                                                                                                                                                                     | Ask me anything                                         |
| `ORACLE_FEED_KEY`                                                                                                                                                                                                                                                                                                                                                                                                    | Backend, Ask me anything                                |

## Setup scripts

The setup scripts run once from a workstation. They read server names, folders and accounts from the environment and stop when one is missing; nothing private is in the repository. They share the helpers for dokku over SSH in `deploy/dokku.sh`.

| Script                                        | Requires                                                                                                          |
| --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
The servers are SSH aliases: `MAIN_SERVER` and `dokku` for Mado, `DATA_SERVER` and `DATA_DOKKU` for Kura, `RUNNER_SERVER` and `RUNNER_DOKKU` for Kamado. `autodeploy/setup.sh` installs Kamado's aliases into Kura's autodeploy, so Kura's SSH config must know them too.

| Script                                        | Requires                                                                                                                                        |
| --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `autodeploy/setup.sh`                         | `DATA_SERVER`, `DATA_DOKKU`, `RUNNER_SERVER`, `RUNNER_DOKKU`, `SPEEDLAB_DIR`, `RUNNER_WORKING_DIR`, `RUNNER_SIGNALS_DIR`, `WHEELHOUSE_DIR`       |
| `maintainer/setup.sh`                         | `DATA_SERVER`, `DATA_DOKKU`, `SPEEDLAB_DIR`, `FASTDATA_DIR`, `RUNNER_SIGNALS_DIR`                                                               |
| `autodeploy/pypi.sh`                          | `DATA_SERVER`, `DATA_DOKKU`, `FASTDATA_DIR`                                                                                                     |
| `runner/setup.sh`                             | `RUNNER_SERVER`, `RUNNER_DOKKU`, `RUNNER_WORKING_DIR`                                                                                           |
| `runner/deploy.sh`                            | `RUNNER_SERVER`, `RUNNER_DOKKU`, `WHEELHOUSE_DIR`                                                                                               |
| `lake/dokku/deploy.sh`                        | `DATA_SERVER`, `DATA_DOKKU`, `WHEELHOUSE_DIR`                                                                                                   |
| `wheelhouse.sh`                               | `DATA_SERVER`, `RUNNER_SERVER`, `WHEELHOUSE_DIR`                                                                                                |
| `backups/setup.sh`                            | `DATA_SERVER`, `DATA_DOKKU`, `MAIN_SERVER`, `SPEEDLAB_DIR`, `FASTDATA_DIR`                                                                      |
| `backups/authorize-main.sh`                   | `DATA_SERVER`, `MAIN_SERVER`, `SPEEDLAB_DIR`                                                                                                    |
| `ops/setup.sh`                                | `DATA_SERVER`, `DATA_DOKKU`, `MAIN_SERVER`, `SPEEDLAB_DIR`                                                                                      |
| `disk/setup.sh`                               | `DATA_SERVER`, `MAIN_SERVER`                                                                                                                    |
| `proxy/setup.sh`                              | `DATA_SERVER`, `MAIN_SERVER`                                                                                                                    |
| `vaultwarden/setup.sh`                        | `MAIN_SERVER`, `VAULT_HOST`, `VAULTWARDEN_OWNER_EMAIL`                                                                                          |
| `hardening/setup.sh <server>` | `MAIN_SERVER`, `RUNNER_SERVER`, `DATA_SERVER`, `HOME_NETWORK` |
| `lake/dokku/setup.sh`                         | `DATA_SERVER`, `DATA_DOKKU`, `MAIN_SERVER`, `FASTDATA_DIR`, `RUNNER_SIGNALS_DIR`                                                                |
| `lake/dokku/kafka-setup.sh`, `hosts-setup.sh` | `DATA_SERVER`, `DATA_DOKKU`, `FASTDATA_DIR`                                                                                                     |
| `lake/dokku/grafana-setup.sh`                 | `DATA_SERVER`, `DATA_DOKKU`, `MAIN_SERVER`, `FASTDATA_DIR`                                                                                      |
| `lake/dokku/lake-setup.sh`, `lake-keys.sh`    | `DATA_SERVER`, `DATA_DOKKU`, `MAIN_SERVER`                                                                                                      |
| `lake/dokku/gate-setup.sh`                    | `DATA_SERVER`, `DATA_DOKKU`, `MAIN_SERVER`, `DISCORD_OWNER_ID`                                                                                  |
| `maintainer/console-setup.sh`                 | `DATA_SERVER`, `DATA_DOKKU`, `MAIN_SERVER`, after `lake/dokku/gate-setup.sh`                                                                    |
| `lake/dokku/tools-setup.sh`                   | `DATA_SERVER`, `DATA_DOKKU`, `MAIN_SERVER`, `UMAMI_URL`, `BUGSINK_URL`, `UPTIME_URL`, `VAULT_HOST`, `DISCORD_GUILD_ID` |
| `lake/dokku/beszel-setup.sh`                  | `DATA_SERVER`, `DATA_DOKKU`, `MAIN_SERVER`, then `lake/dokku/gate-setup.sh beszel`                                |
| `certs/setup.sh`                              | `MAIN_SERVER`, `OWNER_EMAIL`                                                                                      |

The backend's and Ask me anything's start commands need `TRUSTED_PROXY_IPS`, Ask me anything also its own read-only `LAKE_ACCESS_KEY_ID` and `LAKE_SECRET_ACCESS_KEY`; the host metrics collector needs `HOST_NAME`, `GPU`, `UPLOAD_API_KEY` and `BACKEND_URL`.

## Backups

`deploy/backups/` makes encrypted [restic](https://restic.net/) backups every night at 20:30 UTC from Kura to an offsite store, only of the small data nothing else brings back: every Postgres database of Mado and Kura, the vault and the brand masters. The object store, the lake's bronze layer and the videos stay out, and nothing big is staged on Kura. It keeps 7 daily, 4 weekly and 6 monthly snapshots.

On the 1st of every month a **restore test** restores the main database into a scratch Postgres and the vault, and checks it opens. Uptime Kuma watches both jobs and alerts when the last restore test is older than 35 days; failures also go to Bugsink.

## Disk watch

`deploy/disk/` installs a watch on Mado and Kura that checks every local disk every 10 minutes. Above 85 % it reports to Uptime Kuma and Bugsink (rule `disk_full`), above 90 % as critical; it reports itself down when the check fails.

## Server inventory

`deploy/hosts/setup.sh <ssh-alias> <label>` installs a systemd timer on a server (`mado`, `kura`, `kamado` or `torii`, the owner's home server without Dokku) that sends two reports every minute. `PUT /hosts/<label>/apps` carries its Dokku apps: running or stopped, process count, container CPU and memory, and domains. `PUT /hosts/<label>/system` carries the rest: every Dokku database service with its plugin, state, data size and linked apps; the state of nginx, nsd, CrowdSec, fail2ban, Docker, PostgreSQL, Redis, WireGuard, the Beszel agent, Pi-hole and unbound where installed; every systemd timer with its last run and result; and every cron job of the users and of `/etc/cron.d` that no package ships, named without its arguments, with its last run and outcome taken from the log it appends to (a last line that mentions a failure or error counts as failed; a job without a log stays unknown). It reads the upload key from the backend over SSH and keeps it readable by root only; re-running the setup installs a new version of the report.

On Kura, the server of Uptime Kuma, the setup also installs `deploy/hosts/uptime/`: a reader in its own venv that a timer runs every five minutes. It logs in to Kuma over the container network (Kuma's own login is off behind the owner's gate), adds every URL of `monitors.yaml` that no monitor watches yet as an HTTP monitor with the default notification, deletes the monitor of each URL under its `retired` key, and sends `PUT /hosts/kura/uptime` with each monitor's domain, current status and uptime over 24 hours and 30 days. `monitors.yaml` lists every public domain of every running app on Mado and Kura; Kamado serves none. Kura cannot reach the home server, so its setup installs a cron job that calls the URL of its Kuma push monitor every minute; it needs that URL in a root-only file next to the upload key first, and since the home server resolves through its own Pi-hole, the beat also proves its DNS answers.

The owner sees every server at `https://www.datenwissenschaften.com/en/admin`, behind the single sign-on (`lake/dokku/gate-setup.sh datenwissenschaften`). The backend's `GET /admin/inventory` checks the owner's session itself, returns each server's latest CPU, memory, disk and GPU metrics, shows a server as off and its system report as stale once they are three minutes old, and lists the outside services with a status from what it already knows: the Twitch token it holds, the Discord bot's presence, the last CI runs on main, the stream overlay's heartbeat from the OBS host, the nightly backup job, the wildcard certificate timer and the domains' expiry from RDAP, checked once a day. A service without such a signal shows as unknown. Each server lists the Kuma monitors of its running apps' domains with a summary (monitors, how many are down, mean uptime over a day and a month); monitors without such a domain, like the push checks, are listed on their own, and the numbers count as stale after 15 minutes without a report. The page groups the apps by project across the servers and lists everything that fails at the top.

## Ops gate

`deploy/ops/` installs the [ops gate](code/maintainer.md#the-ops-gate) on Mado and Kura: `ops-gate` from PyPI in a root-owned venv at `/opt/ops-gate`, a user whose SSH key may only run `ops-gate serve`, sudo rules generated by `ops-gate sudoers` from `verbs.toml`, the backend's public signing key as `/etc/ops-gate/approver.pub`, the backend's approvals URL and a timer that runs `ops-gate update` every two minutes to install newly enabled verb tables.

## Vaultwarden

`deploy/dns/secondary.sh` makes the data server the second nameserver: every zone on the web server notifies it and transfers to it over a shared key, and the script checks that both answer with the same serial for every zone.

`deploy/vaultwarden/` sets up the vault hardened: no sign-ups, invitations, hints, Sends or emergency access, rate-limited logins and fail2ban. A watch every 15 minutes reports admin logins, failed logins, bans and new devices to Bugsink, and a weekly update backs up first and rolls back when the new version is unhealthy.

## Hardening

`deploy/hardening/setup.sh <server>` gives a server the web server's protection: fail2ban with the `sshd` jail and [CrowdSec](https://www.crowdsec.net/) from its official apt repository with the community blocklist, the `linux` and `sshd` collections, `nginx` and `base-http-scenarios` where nginx runs, and the nftables firewall bouncer, which also drops forwarded traffic to Docker's published ports. CrowdSec is never enrolled in its Console. Both allow every server's own address and the owner's home network (`HOME_NETWORK`, in CIDR form), because the servers ssh into each other for deploys, secrets and backups. A re-run changes nothing; it never touches the sshd configuration or ufw, and it fails when the local API, the bouncer, the `sshd` jail or the allowlist does not check out.

## Unknown subdomains

`deploy/certs/` gives every unknown subdomain of retrospeedlab.com and datenwissenschaften.com the branded 404 page over HTTPS instead of a TLS error. [lego](https://go-acme.github.io/lego/) gets one Let's Encrypt wildcard certificate per domain with the DNS-01 challenge: a hook writes the challenge record into the self-hosted NSD zone, bumps its serial and reloads the zone. A timer renews both certificates twice a day once they have less than 30 days left and reloads nginx after `nginx -t` passes. Every other unknown name still gets no answer.

## Monitoring

| Tool            | Watches                                                                                                       |
| --------------- | ------------------------------------------------------------------------------------------------------------- |
| Bugsink         | Application errors, the backend's alert rules, deploy rollbacks, secrets sync, backups, the vault             |
| Uptime Kuma     | Every public service, the nightly backup, the restore test and the vault watch                                |
| Grafana + Tempo | OpenTelemetry traces of the lab, experiments, the search bandit, search turns, PPO training and the machines  |

All three sit behind the owner's single sign-on and are never linked from the public site.

## Releases

Every game-version change ships the itch.io pack: the release notes are `python -m retrospeedlab.arcade.itch notes`, and when they differ from the last release the pack is built, pushed to itch.io with butler and tagged as a new release. Players never wait for a manual release.

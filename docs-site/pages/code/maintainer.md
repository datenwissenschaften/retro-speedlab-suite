---
description: "RetroSpeedLab's automated developers: Claude on repo-steward fixes errors, works the plans and ships every change through CI-checked pull requests."
---

# Maintainer

The automated development team is [repo-steward](https://github.com/datenwissenschaften/repo-steward): Claude works the Bugsink issues, the owner's requests and the implementation plans and builds every change; a commit that passes the suite's checks becomes a pull request, merged once CI passes. It is fully autonomous: it decides on its own, asks Codex for a second opinion before a risky, irreversible or public step, and tells the owner afterwards. Its README describes how a session, the checks, the plans, the sandbox and the ops tools work. The suite pins it in `pyproject.toml` (`repo-steward==0.6.1`) and only holds RetroSpeedLab's setup, in `deploy/maintainer/`:

| File                   | What it holds                                                                                                                      |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `steward.yaml`         | The repository, no owner paths, the models, no quiet window (the lab runs only by hand), the backend, the console with its theme and time zone and no shortcuts, the interview wait, Bugsink and the ops verb table |
| `brief.md`             | What RetroSpeedLab is, what to measure first, what comes next, the ratings and the product rules                                   |
| `skills/`              | The product skills beside repo-steward's own: `platform`, `lakehouse`, `speedrun`, `music-round`, `failure-patterns`, `servers` and `second-opinion` |
| `Dockerfile`           | repo-steward with its agent sandbox and the suite's toolchain (Java for Spark, ffmpeg, Node, Codex for the article covers)         |
| `Procfile`, `app.json` | `repo-steward inbox` as the worker with the console, `repo-steward run` every three hours, and the [articles](articles.md)        |
| `console-setup.sh`, `console/` | `steward.retrospeedlab.com`: the name and certificate on Mado, the tunnel from Kura and the unbuffered proxy |
| `fonts/`               | The cabinet's Silkscreen pixel font for the console's headings, with its licence |

Every green pull request merges, CI, deployment and the maintainer itself included (`owner_paths: []`). The backend's `maintainer` routes take repo-steward's run records and sign the ops tables, and `/autonomy/switch` holds the plans.

## The ops gate

The maintainer never gets a shell on a server. Each server runs [ops-gate](https://github.com/datenwissenschaften/ops-gate) (`ops-gate serve`) as the only command its SSH key may run, with the fixed verbs of `deploy/ops/verbs.toml`:

| Class          | Verbs                                                                                         | Limit      |
| -------------- | --------------------------------------------------------------------------------------------- | ---------- |
| Read           | `disk`, `docker-usage`, `containers`, `gate-table`, `app-status`, `app-logs`, `journal`       | 60 an hour |
| Repair         | `prune-builder`, `cap-builder`, `prune-images`, `prune-containers`, `restart`, `kafka-topics` | 3 an hour  |
| Guarded repair | `retire`, `vacuum-journal`, `restart-guarded`                                                 | 3 an hour  |

The maintainer runs every verb itself; nothing waits for the owner's signature. Before any repair it asks Codex for a second opinion on the evidence, and each step goes into the daily digest. The gate keeps its limits: it checks every argument, never restarts the maintainer, and restarts Bugsink or a database only through `restart-guarded`. No verb deletes volumes, databases, backups or user data, and none scales an app.

Guardrails the maintainer never crosses: no new costs, no permanent deletion of user data, databases or backups, no AI beyond the existing Claude and Codex subscriptions, at most three public posts a day per channel with numbers only from RetroSpeedLab's own data, and it never resumes the search or wakes the GPU server. It pings the owner directly only for a public outage over 15 minutes it cannot fix, anything with money, accounts, logins or registrars, and security incidents.

A new verb is one entry in `verbs.toml`, a line in `deploy/maintainer/skills/servers/SKILL.md` and tests; when it runs a program the gate does not run yet, that program also joins `programs` in `verbs.toml`. It reaches the servers only after the owner approves an "enable" card for that commit on the same decision page; a timer on each server installs the signed table.

## The console

`repo-steward inbox` serves the owner's console on port 8000 of the `worker` container, a chat with the maintainer: what needs the owner first, then what is in work, then what is done. Requests, threads, plan news, Bugsink alerts, ops approvals and the cards other services put in through its producer API with `CONSOLE_API_KEY`, the [articles](articles.md) and the backend's Pause switch and A/B winners, arrive as messages. It has no shortcut buttons: the owner reads the numbers in Umami. It is public at `steward.retrospeedlab.com`: `deploy/maintainer/console-setup.sh` gives the name and its certificate to the `retro-speedlab-steward` app on Mado, whose nginx carries every request, the event stream unbuffered, through an ssh tunnel that Kura opens to the worker's `127.0.0.1:18195`. The console signs the owner in itself, so it sits behind no owner gate.

It wears the cabinet's look: brass on ink, headings in the Silkscreen pixel font from `deploy/maintainer/fonts/`, which the steward serves itself, and faint scanlines. Times read as *2 h ago* in `Africa/Johannesburg`. A running session can interview the owner on a product decision in its thread; the question is pushed, and after 20 minutes without an answer the session goes on with its recommendation.

The console and the backend's decision page use the backend's Discord app. Its redirects are `https://steward.retrospeedlab.com/auth/discord` and `https://api.retrospeedlab.com/maintainer/decisions/discord`.

## Configuration

The image sets `REPO_STEWARD_CONFIG` to `/app/deploy/maintainer/steward.yaml`, the file where it lies, so the font next to it resolves. Vaultwarden fills `GITHUB_TOKEN`, `BACKEND_API_KEY` (the value of `UPLOAD_API_KEY`), `BUGSINK_API_BASE`, `BUGSINK_API_TOKEN`, `BUGSINK_TEAM_ID`, `BUGSINK_DSN`, `DISCORD_OWNER_ID`, `DISCORD_CLIENT_SECRET`, `CONSOLE_SESSION_SECRET`, `VAPID_PRIVATE_KEY`, `CONSOLE_API_KEY` and `CLAUDE_CODE_OAUTH_TOKEN`; `DISCORD_CLIENT_ID`, the backend's, is set once with `deploy/maintainer/setup.sh`.

---
description: "RetroSpeedLab's automated developers: Claude on repo-steward fixes errors, works the plans and ships every change through CI-checked pull requests."
---

# Maintainer

The automated development team is [repo-steward](https://github.com/datenwissenschaften/repo-steward): Claude works the Bugsink issues, the owner's requests and the implementation plans and builds every change; a commit that passes the suite's checks becomes a pull request, merged once CI passes. It is fully autonomous: it decides on its own, asks Codex for a second opinion before a risky, irreversible or public step, and tells the owner afterwards. Its README describes how a session, the checks, the plans, the sandbox and the ops tools work. The suite pins it in `pyproject.toml` (`repo-steward==0.11.0`) and only holds RetroSpeedLab's setup, in `deploy/maintainer/`:

| File                   | What it holds                                                                                                                      |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `steward.yaml`         | The repository, no owner paths, the models, no quiet window (the lab runs only by hand), the backend, the owner's Discord channel and digest hour, Bugsink and the ops verb table |
| `brief.md`             | What RetroSpeedLab is, its goal and engagement tests, what to measure first, what comes next, the ratings and the product rules    |
| `skills/`              | The product skills beside repo-steward's own: `platform`, `lakehouse`, `speedrun`, `music-round`, `failure-patterns`, `servers` and `second-opinion` |
| `Dockerfile`           | repo-steward with its agent sandbox and the suite's toolchain (Java for Spark, ffmpeg, Node, Codex for the article covers)         |
| `Procfile`, `app.json` | `repo-steward inbox` as the worker, `repo-steward run` every three hours, and the [articles](articles.md)                         |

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

A new verb is one entry in `verbs.toml`, a line in `deploy/maintainer/skills/servers/SKILL.md` and tests; when it runs a program the gate does not run yet, that program also joins `programs` in `verbs.toml`. After the merge the maintainer asks the backend to sign the new table (`POST /maintainer/ops-tables/{commit}`). The backend signs a commit of main only while the table's `user`, `purpose`, `hosts`, `programs` and `apps` equal the constants in `src/retrospeedlab/backend/maintainer/ops.py` (a table that changes them is answered with a 503, so the steward asks again once the backend with that change is deployed), and on its own only while the table is no wider than the last one it signed: no new or changed verb (its `about` aside), no limit with more calls or a shorter window, no argument with a wider range or more choices, no higher `approval_seconds`, `output_characters` or `step_seconds`. A wider table is refused and the owner is asked once, by mention in their channel: a headline, each new verb with what it does, the changed verbs and looser limits on a line each, and the short commit. Its *Sign* button signs it, as `/sign-ops-table commit:<commit>` does, and until then the gates keep the last signed table. The ask is deleted once a table is signed or a newer ask replaces it. A timer on each server installs the signed table, and the digest tells the enabling or the refusal.

## Discord

Discord is the owner's only surface. `repo-steward inbox` reads the owner's private channel (`DISCORD_STEWARD_CHANNEL`) through the bot's REST API, without a gateway: a message of the owner (`DISCORD_OWNER_ID`) there is a request, answered in a thread of that message, and a reply in the thread continues the work; `pause plans`, `resume plans` and `work on <plan>` are answered at once. Every morning at 08:00 in `Africa/Johannesburg` one digest says what the maintainer merged, fixed and decided and what is still open. An outage, a Bugsink alert of a server project, is posted at once with a thread for its work. The session tool `escalate` is the only message that mentions the owner: a public outage over 15 minutes it cannot fix, money or accounts, and security incidents, each as what happened and the one step. A wider ops table, which only the owner signs, is the backend's own mention. The steward deletes its own messages once they are done: an outage and its thread when Bugsink resolves it, an escalation with its thread, a held pull request's mention once it merges, closes or moves on, the last digest when the next one posts, and an answer to a command a day later; it never deletes what the owner wrote.

The backend tells the owner the same channel when it ships an A/B winner, the [articles](articles.md) tell each draft's new state, and the backend's bot offers `/pause` and `/resume`, which only the owner's account may use.

## Configuration

The image sets `REPO_STEWARD_CONFIG` to `/app/deploy/maintainer/steward.yaml`. Vaultwarden fills `GITHUB_TOKEN`, `BACKEND_API_KEY` (the value of `UPLOAD_API_KEY`), `BUGSINK_API_BASE`, `BUGSINK_API_TOKEN`, `BUGSINK_TEAM_ID`, `BUGSINK_DSN`, `DISCORD_BOT_TOKEN`, `DISCORD_OWNER_ID` and `CLAUDE_CODE_OAUTH_TOKEN`. `DISCORD_STEWARD_CHANNEL`, the id of the owner's private channel, is plain configuration on the maintainer and the backend, like the guild id.

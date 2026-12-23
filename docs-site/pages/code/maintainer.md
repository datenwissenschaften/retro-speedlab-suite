---
description: "RetroSpeedLab's automated developers: Claude on repo-steward fixes errors, works the plans and ships every change through CI-checked pull requests."
---

# Maintainer

My crew of AI agents keeps the workshop running. They fix faults, build changes and ship only what passes every check. The owner hears about it afterwards, or at once when something serious needs them.

## How it works

- The crew reads error reports, the owner's requests and the plans, then writes the fix.
- Every change passes the automatic checks before it ships. Changes to the crew's own permissions also need a second AI's approval.
- The crew cannot log in to the servers. It may only run a short list of safe repair commands, with limits.
- It reports in Discord: a daily summary, outages as they happen, and a direct ping to the owner only for serious trouble.

## For engineers

[repo-steward](https://github.com/datenwissenschaften/repo-steward) is RetroSpeedLab's development team. Claude works the Bugsink issues, the owner's requests and the implementation plans; a commit that passes the suite's checks becomes a pull request that merges once CI passes, or once Codex also approves where the steward guards itself. It decides alone, gets a Codex second opinion before any risky, irreversible or public step, and reports afterwards.

repo-steward's README covers sessions, checks, plans, sandbox and ops tools. The suite pins it in `pyproject.toml` (`repo-steward==0.11.0`) and keeps RetroSpeedLab's setup in `deploy/maintainer/`:

| File                   | What it holds                                                                                                                |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `steward.yaml`         | Repository, models, backend, Bugsink, ops verb table, owner channel and digest hour, the Codex review paths; no quiet window |
| `brief.md`             | What RetroSpeedLab is, its goal, engagement tests, what to measure first and next, ratings, product rules                    |
| `skills/`              | Product skills: `platform`, `lakehouse`, `speedrun`, `music-round`, `failure-patterns`, `servers`, `second-opinion`          |
| `Dockerfile`           | repo-steward, its agent sandbox and the toolchain: Java for Spark, ffmpeg, Node, Codex for reviews and article covers        |
| `Procfile`, `app.json` | `repo-steward inbox` as the worker, `repo-steward run` every three hours, the [articles](articles.md)                        |

Green pull requests merge on their own. Those touching `src/retrospeedlab/backend/maintainer/`, `deploy/maintainer/steward.yaml`, `deploy/ops/` or `.github/` also need Codex's approval (`review:` in `steward.yaml`); if Codex objects or cannot review, the pull request waits for the owner's merge. The backend's `maintainer` routes take run records and sign ops tables; `/autonomy/switch` holds the plans.

### Guardrails

- No new costs and no AI beyond the existing Claude and Codex subscriptions.
- No permanent deletion of user data, databases or backups.
- At most three public posts a day per channel, with numbers only from RetroSpeedLab's own data.
- Never resumes the search or wakes the GPU server.

### The ops gate

The maintainer never gets a shell. Each server runs [ops-gate](https://github.com/datenwissenschaften/ops-gate) (`ops-gate serve`) as the only command its SSH key may run, with the fixed verbs of `deploy/ops/verbs.toml`:

| Class          | Verbs                                                                                         | Limit      |
| -------------- | --------------------------------------------------------------------------------------------- | ---------- |
| Read           | `disk`, `docker-usage`, `containers`, `gate-table`, `app-status`, `app-logs`, `journal`       | 60 an hour |
| Repair         | `prune-builder`, `cap-builder`, `prune-images`, `prune-containers`, `restart`, `kafka-topics` | 3 an hour  |
| Guarded repair | `retire`, `vacuum-journal`, `restart-guarded`                                                 | 3 an hour  |

The maintainer runs every verb itself, checks the evidence with Codex before a repair, and logs each step in the digest. The gate checks every argument, never restarts the maintainer, and restarts Bugsink or a database only via `restart-guarded`. No verb deletes volumes, databases, backups or user data, or scales an app.

#### Add a verb

1. Add an entry to `verbs.toml`, a line to `deploy/maintainer/skills/servers/SKILL.md`, and tests. A new program also joins `programs` in `verbs.toml`.
2. After the merge, the maintainer asks the backend to sign: `POST /maintainer/ops-tables/{commit}`.
3. The backend signs a main commit only while `user`, `purpose`, `hosts`, `programs` and `apps` equal the constants in `src/retrospeedlab/backend/maintainer/ops.py`. Otherwise it answers 503, and the steward retries once that backend change is deployed.
4. It signs alone only a table no wider than the last: no new or changed verb (`about` aside), no limit with more calls or a shorter window, no wider argument range or more choices, no higher `approval_seconds`, `output_characters` or `step_seconds`.
5. A wider table asks the owner once, by mention: a headline, new verbs and what they do, changed verbs and looser limits, the short commit. _Sign_, or `/sign-ops-table commit:<commit>`, signs it; until then the gates keep the last signed table. The ask disappears once signed or replaced.
6. A timer on each server installs the signed table; the digest reports it or the refusal.

### Discord

Discord is the owner's only surface. `repo-steward inbox` reads the owner's private channel (`DISCORD_STEWARD_CHANNEL`) over the bot's REST API, no gateway.

- **Requests.** An owner message (`DISCORD_OWNER_ID`) is a request, answered in its thread; replies there continue the work. `pause plans`, `resume plans` and `work on <plan>` answer at once.
- **Digest.** Daily at 08:00 `Africa/Johannesburg`: what was merged, fixed and decided, and what is open.
- **Outages.** A Bugsink alert of a server project posts at once, with a thread for the work.
- **Mentions.** The owner is mentioned for a pull request held for their merge, and through `escalate`: a public outage over 15 minutes it cannot fix, money, accounts, logins or registrars, and security incidents. Each says what happened and the one step to take. The backend mentions the owner for a wider ops table.
- **Cleanup.** The steward deletes its finished messages (resolved outages and escalations with their threads, a held pull request's mention once it moves on, the previous digest, command answers after a day), never the owner's.

The backend also posts there when it ships an A/B winner, the [articles](articles.md) post each draft's state, and the backend's bot offers `/pause` and `/resume` to the owner only.

### Configuration

The image sets `REPO_STEWARD_CONFIG` to `/app/deploy/maintainer/steward.yaml`. Vaultwarden fills `GITHUB_TOKEN`, `BACKEND_API_KEY` (the value of `UPLOAD_API_KEY`), `BUGSINK_API_BASE`, `BUGSINK_API_TOKEN`, `BUGSINK_TEAM_ID`, `BUGSINK_DSN`, `DISCORD_BOT_TOKEN`, `DISCORD_OWNER_ID` and `CLAUDE_CODE_OAUTH_TOKEN`. `DISCORD_STEWARD_CHANNEL`, the private channel's id, is plain configuration on the maintainer and backend, like the guild id.

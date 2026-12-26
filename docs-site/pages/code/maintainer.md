---
description: "RetroSpeedLab's automated developers: Claude on repo-steward fixes errors, works the plans and ships every change through CI-checked pull requests."
---

# Maintainer

![A crew of brass robots fixes a leaking pipe, carries a gear and shows a board of green lamps in front of a big engine](../assets/illustrations/code-maintainer.webp)

My crew of AI agents keeps the workshop running. They fix faults, build changes and ship only what passes every check.

## How it works

- The crew reads error reports, the owner's requests and the plans, then writes the fix.
- Every change passes the automatic checks before it ships. Changes to the crew's own permissions also need a second AI's approval.
- The crew cannot log in to the servers. It may only run a short list of safe repair commands, with limits.

## For engineers

[repo-steward](https://github.com/datenwissenschaften/repo-steward) is RetroSpeedLab's development team: Claude works the Bugsink issues, the owner's requests and the implementation plans in `docs/`, and a commit that passes the suite's checks becomes a pull request that merges once CI passes. Its README covers sessions, checks, plans, sandbox and ops tools.

The suite pins it in `pyproject.toml` (`repo-steward==0.12.1`) and keeps RetroSpeedLab's setup in `deploy/maintainer/`:

| File                   | What it holds                                                                                                       |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `steward.yaml`         | Repository, models, backend, Bugsink, ops verb table, owner channel and digest hour, the Codex review paths         |
| `brief.md`             | What RetroSpeedLab is, its goal and its product rules                                                               |
| `skills/`              | Product skills: `platform`, `lakehouse`, `speedrun`, `music-round`, `failure-patterns`, `servers`, `second-opinion` |
| `Dockerfile`           | repo-steward, its agent sandbox and the toolchain                                                                   |
| `Procfile`, `app.json` | `repo-steward inbox` as the worker, `repo-steward run` every three hours, the [articles](articles.md)               |

Pull requests touching `src/retrospeedlab/backend/maintainer/`, `deploy/maintainer/steward.yaml`, `deploy/ops/` or `.github/` also need Codex's approval (`review:` in `steward.yaml`); if Codex objects or cannot review, the pull request waits for the owner.

### The ops gate

The maintainer never gets a shell. Each server runs [ops-gate](https://github.com/datenwissenschaften/ops-gate) (`ops-gate serve`) as the only command its SSH key may run, with the fixed verbs of `deploy/ops/verbs.toml`: read verbs (60 an hour), repairs and guarded repairs (3 an hour). No verb deletes volumes, databases, backups or user data, or scales an app.

#### Add a verb

1. Add an entry to `verbs.toml`, a line to `deploy/maintainer/skills/servers/SKILL.md`, and tests. A new program also joins `programs` in `verbs.toml` and in `REACH` of `src/retrospeedlab/backend/maintainer/ops.py`.
2. After the merge, the maintainer asks the backend to sign: `POST /maintainer/ops-tables/{commit}`.
3. The backend signs a main commit only while `user`, `purpose`, `hosts`, `programs` and `apps` equal the constants in `src/retrospeedlab/backend/maintainer/ops.py`; otherwise it answers 503.
4. It signs alone only a table no wider than the last: no new or changed verb (`about` aside), no looser limit, no wider argument, no higher `approval_seconds`, `output_characters` or `step_seconds`.
5. A wider table asks the owner once in Discord; _Sign_, or `/sign-ops-table commit:<commit>`, signs it. Until then the gates keep the last signed table.
6. A timer on each server installs the signed table.

### Configuration

The image sets `REPO_STEWARD_CONFIG` to `/app/deploy/maintainer/steward.yaml`. Vaultwarden fills `GITHUB_TOKEN`, `BACKEND_API_KEY` (the value of `UPLOAD_API_KEY`), `BUGSINK_API_BASE`, `BUGSINK_API_TOKEN`, `BUGSINK_TEAM_ID`, `BUGSINK_DSN`, `DISCORD_BOT_TOKEN`, `DISCORD_OWNER_ID` and `CLAUDE_CODE_OAUTH_TOKEN`. `DISCORD_STEWARD_CHANNEL`, the owner's private channel, is plain configuration on the maintainer and backend.

# Maintainer

The automated development team is [repo-steward](https://github.com/datenwissenschaften/repo-steward): Claude and Codex work the Bugsink issues, the owner's requests from Discord and the implementation plans, review each other's commits, open pull requests and merge them once CI passes. Its README describes how a session, the review, the plans, the sandbox and the ops tools work. The suite pins it in `pyproject.toml` (`repo-steward==0.1.0`) and only holds RetroSpeedLab's setup, in `deploy/maintainer/`:

| File                   | What it holds                                                                                                                      |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `steward.yaml`         | The repository, the owner paths, the models, the lab window, the backend, the Discord channel, Bugsink and the ops verb table      |
| `brief.md`             | What RetroSpeedLab is, what to measure first, what comes next, the ratings and the product rules                                   |
| `skills/`              | The product skills beside repo-steward's own: `platform`, `lakehouse`, `speedrun`, `music-round`, `failure-patterns` and `servers` |
| `Dockerfile`           | repo-steward with its agent sandbox and the suite's toolchain (Java for Spark, ffmpeg, Node, Codex)                                |
| `Procfile`, `app.json` | `repo-steward inbox` as the worker, `repo-steward run` every three hours, and the [articles](articles.md)                          |

Only the owner merges a pull request that touches `deploy/`, `src/retrospeedlab/backend/maintainer/`, `.github/`, `.agents/`, `.claude/`, `AGENTS.md` or `CLAUDE.md`. The backend's `maintainer` routes answer repo-steward's button clicks, ops proposals and run records, and `/autonomy/switch` holds the plans.

## The ops gate

The maintainer never gets a shell on a server. Each server runs [ops-gate](https://github.com/datenwissenschaften/ops-gate) (`ops-gate serve`) as the only command its SSH key may run, with the fixed verbs of `deploy/ops/verbs.toml`:

| Class          | Verbs                                                                                   | Limit      |
| -------------- | --------------------------------------------------------------------------------------- | ---------- |
| Read           | `disk`, `docker-usage`, `containers`, `gate-table`, `app-status`, `app-logs`, `journal` | 60 an hour |
| Repair         | `prune-builder`, `prune-images`, `prune-containers`, `restart`, `kafka-topics`          | 3 an hour  |
| Needs approval | `retire`, `vacuum-journal`, `restart-guarded`                                           | 6 an hour  |

The maintainer can only **propose** an approval verb. The owner sees it as a card with Approve and Deny; on Approve the backend signs a single-use approval for exactly those words on that server, valid for 14 minutes, and the gate checks the signature and the nonce before it runs. Deny means it never runs.

A new verb is one entry in `verbs.toml`, a line in `deploy/maintainer/skills/servers/SKILL.md` and tests; when it runs a program the gate does not run yet, that program also joins `programs` in `verbs.toml`. It reaches the servers only after the owner approves an "enable" card for that commit; a timer on each server installs the signed table.

## Configuration

The image sets `REPO_STEWARD_CONFIG` to `/app/steward.yaml`. Vaultwarden fills `GITHUB_TOKEN`, `BACKEND_API_KEY` (the value of `UPLOAD_API_KEY`), `BUGSINK_API_BASE`, `BUGSINK_API_TOKEN`, `BUGSINK_TEAM_ID`, `BUGSINK_DSN`, `DISCORD_BOT_TOKEN`, `DISCORD_OWNER_ID` and `CLAUDE_CODE_OAUTH_TOKEN`; `DISCORD_MAINTAINER_CHANNEL` is set once with `deploy/maintainer/setup.sh`.

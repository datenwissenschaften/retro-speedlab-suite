# Maintainer

`src/retrospeedlab/maintainer/` is the automated development team. Claude and Codex work the Bugsink issues and the owner's requests, review each other's commits, open pull requests and merge them once CI passes. The owner talks to them in one Discord channel.

```bash
uv run python -m retrospeedlab.maintainer inbox
uv run python -m retrospeedlab.maintainer run
uv run python -m retrospeedlab.maintainer ask --message "Why did the relay stop?"
uv run python -m retrospeedlab.maintainer article
uv run python -m retrospeedlab.maintainer launch
uv run python -m retrospeedlab.maintainer article-art a-published-slug --out art
```

| Command       | What it does                                                                                                   |
| ------------- | -------------------------------------------------------------------------------------------------------------- |
| `inbox`       | The long-running worker: every 30 seconds it reads Bugsink, Discord, sessions, plans, merges and button clicks |
| `run`         | One scheduled session that picks the most useful task; every three hours                                       |
| `ask`         | One session on an instruction from the owner                                                                   |
| `article`     | Drafts the weekly technical article; Mondays at 06:00                                                          |
| `launch`      | Drafts the next due open-source launch article; Mondays and Thursdays at 08:00                                 |
| `article-art` | Redraws the cover and figures of a published article in the brand style into a folder; run by hand             |

Only one session runs at a time.

## From an issue to a merge

1. **Bugsink to Discord.** Every Bugsink issue becomes one card in the maintainer channel with a short summary. Comments are mirrored both ways, and the card closes when the issue resolves.
2. **A session.** The maintainer clones this repository on a fresh branch, installs its skills (`maintainer/skills/`: fix a bug, test-driven development, systematic debugging, CI triage, the lakehouse, the speedrun, ops and more) and works the task.
3. **The other model reviews.** Code fixes for Bugsink issues are written by Codex and reviewed by Claude; everything else is written by Claude and reviewed by Codex.
4. **Checks.** Every check from `AGENTS.md` runs in the sandbox. A failed check or a rejected review drops the commit.
5. **Merge.** A pull request carries the reviewer's approval of its exact commit and merges itself once CI is green. Red CI sends the failure logs back to the thread. Nothing merges during the lab window, and a pull request that changes `.github/`, `deploy/`, the maintainer, `.agents/`, `.claude/`, `AGENTS.md` or `CLAUDE.md` waits for the owner's merge.

The owner's messages and thread replies in the channel become sessions too, so a request in Discord turns into a reviewed pull request.

Every Discord text passes `maintainer/interface/brief.py`: workspace paths go, repeated lines show once and anything over 300 characters ends at its last whole line, sentence or word. A session posts one result note, and a card never repeats its status line in its thread lines. A card whose status needs the owner gets **✅ Done — check again**: the click queues a verify session for that thread, the card shows Checking…, and the session's answer replaces it (✅ when the fix holds, otherwise the one step still missing). When that answer starts with ✅ on a code issue, `IssueBoard.resolve` resolves it in Bugsink and closes the card the way a Bugsink-side resolve does; only that verify session can resolve, and a failed resolve leaves the card open with one line saying so.

## Plans

When no request, Bugsink issue or session is waiting, outside the lab window and the usage limits, the inbox works through the implementation plans (`docs/*-implementation-plan.md` on `main`): [kanso-runner](https://github.com/datenwissenschaften/kanso) picks the step and writes its prompt, and `maintainer/plans.py` runs the session, waits for its pull request and takes the owner's commands. One plan at a time, oldest first, one step per session.

- **Steps** are the top-level items under `## Steps` or `## Open work`. A plan with a `## Design` and no steps gets a first session that splits the design into steps.
- **`(owner)`** at the start of an item (`1. (owner) **Cutover** ...`) marks it as the owner's or as waiting for the owner's go; the maintainer never works it.
- **A session** implements exactly the next step with Kanso and removes it from the plan in the same pull request, or narrows it with a new next action; a step too big for one session is split in the plan first. The last step deletes the plan.
- **The next step** starts only once that pull request merged. Red CI closes it and hands its logs to the next session; a step that fails twice pauses its plan and opens a thread with the failure. A finished plan gets one line in the channel.
- **Steering** from the channel: `work on <plan>` moves a plan first and lifts its pause, `pause plans` and `resume plans` stop and restart the plan work.

The current plan, its step, its pull request and its failures live in the inbox's state file.

## Ratings

Players rate each game in five categories on games.retrospeedlab.com. Every session reads the ratings (`maintainer/ratings.py`): a game whose weakest category has enough ratings on its current version and lies well below the collection gets one improvement, shipped as a patch version whose CHANGELOG entry starts with `Ratings: <Category>`. Once that version has its own ratings, a category that fell is restored in the next patch. Only changes that keep every old run replaying ship on their own; anything else becomes a proposal.

## The ops gate

The maintainer never gets a shell on a server. Each server runs [ops-gate](https://github.com/datenwissenschaften/ops-gate) (`ops-gate serve`) as the only command its SSH key may run, with the fixed verbs of `deploy/ops/verbs.toml`:

| Class          | Verbs                                                                                   | Limit      |
| -------------- | --------------------------------------------------------------------------------------- | ---------- |
| Read           | `disk`, `docker-usage`, `containers`, `gate-table`, `app-status`, `app-logs`, `journal` | 60 an hour |
| Repair         | `prune-builder`, `prune-images`, `prune-containers`, `restart`, `kafka-topics`          | 3 an hour  |
| Needs approval | `retire`, `vacuum-journal`, `restart-guarded`                                           | 6 an hour  |

The maintainer can only **propose** an approval verb. The owner sees it as a card with Approve and Deny; on Approve the backend signs a single-use approval for exactly those words on that server, valid for 14 minutes, and the gate checks the signature and the nonce before it runs. Deny means it never runs.

A new verb is one entry in `verbs.toml`, a line in `maintainer/skills/ops/SKILL.md` and tests; when it runs a program the gate does not run yet, that program also joins `programs` in `verbs.toml`. It reaches the servers only after the owner approves an "enable" card for that commit; a timer on each server installs the signed table.

## The sandbox

Sessions run as a separate unprivileged user with a fixed set of tools. A deny list keeps them from editing `.claude/`, `CLAUDE.md` and `AGENTS.md`; the separate user, not string patterns, keeps them away from the maintainer's secrets. The Codex review runs read-only as the same user and takes the rules from `AGENTS.md` on `main`, so a branch cannot rewrite them. Sessions name the issues they fix; only a merge resolves an issue.

## The weekly article

Every Monday the maintainer gathers the lake's public numbers and 30 days of git history, and Claude writes a technical article with figures in the brand palette, rendered to PNG with the bundled fonts; Codex draws the cover in the brand's shared style block (`web/branding/image-prompts.md`) with two agent portraits and the stage background as reference images. A draft with a number found in neither the facts nor the history is never uploaded. The card follows the draft while the backend's critic reviews it and publishes it to the blog, then LinkedIn and dev.to.

## Open-source launches

Each open-source repository the suite uses gets one launch article, in the order of `LAUNCHES` in `maintainer/articles/launches.py`: ops-gate, kanso-runner, knotbase, repo-steward, experimentation-toolkit and agentic-data-analyst, two a week from 7 December 2026. Every Monday and Thursday `launch` takes the first launch whose earliest date has come and whose README GitHub serves publicly; a repository that is not public yet waits for the next run. Claude writes the article from that README and the lake's public numbers (`LAUNCH.md`, with the weekly article's writing rules from `WRITING.md`), and it goes through the same number check, card, critic and publishing as the weekly article. `articles/launches.json` in the workspace lists the launches already drafted. The backend's critic passes at most three articles a week: the weekly one and two launches.

## Configuration

`maintainer/settings.py` holds the models, the session length and the schedule as constants. The environment provides `GITHUB_TOKEN`, `BUGSINK_API_BASE`, `BUGSINK_API_TOKEN`, `BUGSINK_TEAM_ID`, `UPLOAD_API_KEY`, `DISCORD_BOT_TOKEN`, `DISCORD_MAINTAINER_CHANNEL`, `DISCORD_PROMOTION_CHANNEL`, `DISCORD_OWNER_ID`, `CODEX_HOME` and `CLAUDE_CODE_OAUTH_TOKEN`; `BUGSINK_DSN` is optional.

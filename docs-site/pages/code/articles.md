---
description: "How RetroSpeedLab's agents write technical articles from the lake's numbers and git history, and how a critic publishes them to the blog and dev.to."
---

# Articles

Twice a week I wire home a report from the lab, with real numbers only. A critic reads every draft before anyone else does.

## How it works

- I gather the latest numbers and the code changes, then write the article and draw its pictures.
- A number I can't back up stops the draft.
- A critic reviews it. It lands on my blog once it passes the same checks as my code, then on LinkedIn and dev.to.
- Each open-source tool we use gets one launch article too.

## For engineers

`src/retrospeedlab/articles/` writes RetroSpeedLab's technical articles. The backend's critic reviews each draft and publishes it to the blog, LinkedIn and dev.to. It runs on its own in the maintainer's container.

```bash
uv run python -m retrospeedlab.articles article
uv run python -m retrospeedlab.articles launch
uv run python -m retrospeedlab.articles board
uv run python -m retrospeedlab.articles art a-published-slug --out art
```

| Command   | What it does                                                               |
| --------- | -------------------------------------------------------------------------- |
| `article` | Drafts the technical article; Mondays and Thursdays at 06:00               |
| `launch`  | Drafts the next open-source launch article; Mondays and Thursdays at 08:00 |
| `board`   | The `articles` process: posts each draft's new state every 30 seconds      |
| `art`     | By hand: redraws a published article's cover and figures                   |

### The technical article

Claude writes it from the lake's public numbers and 30 days of git history, with figures in the brand palette and fonts. Codex draws the cover from `web/branding/image-prompts.md`, with two agent portraits and the stage background as references. A draft with a number above ten found in neither the facts nor the history is never uploaded.

Drafts live in `articles/<slug>/` of the maintainer's workspace: Markdown, LinkedIn text, facts, cover, figures, `preview.html`. Each state change, from review to published links, is one line in the owner's Discord channel. A week before the LinkedIn sign-in expires, the owner gets one mention with the renewal link.

### Open-source launches

Each open-source repository the suite uses gets one launch article, two a week from 7 December 2026, in the order of `LAUNCHES` in `articles/launches.py`: ops-gate, kanso-runner, repo-steward, experimentation-toolkit, agentic-data-analyst.

`launch` takes the first one whose date has come and whose README is public on GitHub. Claude writes from that README and the lake's numbers (`LAUNCH.md`, plus the rules in `WRITING.md`); the number check and critic are the same. `articles/launches.json` in the workspace lists what is drafted.

The critic passes at most four articles in any seven days, enough for two technical articles and two launches.

### Publishing

The backend never pushes to the suite's main: main takes pull requests with green checks only. For each passed article it commits the post, its images and its `sitemap.xml` entry onto main's head as the branch `blog/<slug>` and opens one pull request into main; the steward merges it when CI is green and the autodeploy ships it. The datenwissenschaften copy is committed straight to `datenwissenschaften.github.io`.

The hourly retry reuses what is already there: an open or merged pull request for the branch means nothing new, and an existing branch gets only its missing pull request. An open pull request is waiting, not a failure; the 30 minutes for the post to show on www.retrospeedlab.com start when it merges. A pull request closed without merging stops the article. LinkedIn and dev.to wait until both blogs serve the post.

`WEBSITE_GITHUB_TOKEN` needs "Contents: read and write" and "Pull requests: read and write" on `retro-speedlab-suite`, and "Contents: read and write" on `datenwissenschaften.github.io`. A refused call stops the article with that access in its error.

### Configuration

`articles/settings.py` holds models, facts and folders as constants. The environment provides `GITHUB_TOKEN`, `UPLOAD_API_KEY`, `DISCORD_BOT_TOKEN`, `DISCORD_STEWARD_CHANNEL`, `DISCORD_OWNER_ID`, `CODEX_HOME` and `CLAUDE_CODE_OAUTH_TOKEN`; `BUGSINK_DSN` is optional. Codex signs in once for the covers, apart from the maintainer's agent: `codex login --device-auth` in the container.

---
description: "How RetroSpeedLab's agents write technical articles from the lake's numbers and git history, and how a critic publishes them to the blog and dev.to."
---

# Articles

![A brass robot types on a typewriter linked to a telegraph key while a second robot checks a page of charts through a magnifying glass](../assets/illustrations/code-articles.webp)

Twice a week I wire home a report from the lab, with real numbers only. A critic reads every draft before anyone else does.

## How it works

- I gather the latest numbers and the code changes, then write the article and draw its pictures.
- A number I can't back up stops the draft.
- A critic reviews it. It lands on my blog, then on LinkedIn and dev.to.

## For engineers

`src/retrospeedlab/articles/` writes RetroSpeedLab's technical articles; the backend's critic reviews and publishes them. It runs in the maintainer's container and is optional: the backend runs without its keys.

```bash
uv sync --locked --extra maintainer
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

### Writing

Claude writes the technical article from the lake's public numbers and 30 days of git history. Its topic is the uncovered one of `TOPICS` (`articles/topics.py`) that Google's autocomplete suggests the most queries for, and those queries go into the prompt; one draft in five, and every draft once all are covered, picks its own topic. `topics.json` in the articles folder keeps every drafted article's slug with its search topic, or `null` for the writer's own pick, so the experiment can tell search-topic and own-topic articles apart. Its title is a plain `statement` or a reader's `question` (`STYLES` in `articles/titles.py`): until each style has two articles with dev.to views, the style with fewer articles goes next; after that the style with more views per article (`GET /articles/views`, upload key) titles the draft, and one draft in five keeps the other one. `titles.json` keeps each slug's style. A launch article comes from the next public README in `LAUNCHES` (`articles/launches.py`). `LAUNCH.md` and `WRITING.md` hold the prompts. A draft with a number above ten found in neither the facts nor the history is never uploaded. Codex draws the cover from `web/branding/image-prompts.md`.

### Publishing

For each passed article the backend opens a pull request on the branch `blog/<slug>` with the post, its images and its `sitemap.xml` entry, which merges when CI is green, and commits a copy to `datenwissenschaften.github.io`. LinkedIn and dev.to follow once both blogs serve the post; a failed step retries hourly.

### Configuration

`articles/settings.py` holds models, facts and folders as constants. The environment provides `GITHUB_TOKEN`, `UPLOAD_API_KEY`, `DISCORD_BOT_TOKEN`, `DISCORD_STEWARD_CHANNEL`, `DISCORD_OWNER_ID`, `CODEX_HOME` and `CLAUDE_CODE_OAUTH_TOKEN`; `BUGSINK_DSN` is optional. `WEBSITE_GITHUB_TOKEN`, on the backend, needs "Contents: read and write" and "Pull requests: read and write" on `retro-speedlab-suite`, and "Contents: read and write" on `datenwissenschaften.github.io`.

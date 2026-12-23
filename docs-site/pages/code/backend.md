---
description: "The RetroSpeedLab backend: a FastAPI service that stores verified runs, replays human highscores and runs the Discord, Twitch and Bluesky bots."
---

# Backend

`src/retrospeedlab/backend/` is the FastAPI service at [api.retrospeedlab.com](https://api.retrospeedlab.com). It stores what the search relays, serves the website and the stream, replays every human highscore, and runs the bots that talk to Discord, Twitch and Bluesky.

```bash
uv run uvicorn retrospeedlab.backend.main:app
```

The database tables are created at start-up, and `GET /health` answers once it is up.

## API areas

| Area                    | Routes                                                                 | What it does                                                                   |
| ----------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| Live run                | `/live`, `/games`                                                      | The run the search relays, snapshots, movies, videos and knowledge             |
| Lab                     | `/lab-runs`, `/reports`                                                | Lab sessions, their timelines and reports                                      |
| Highscores              | `/highscores`, `/ghosts`, `/seasons`, `/race-hour`                     | Boards, replay verification, ghosts, deaths, seasons, challenge and race hour  |
| Ratings                 | `/games/{slug}/ratings`                                                | Players' one-to-five-star ratings per game, version and category               |
| Players                 | `/auth/discord/*`, `/players/me`                                       | Discord sign-in, your account and its deletion                                 |
| Rotation and engagement | `/rotation`, `/engagement`                                             | The stream schedule, featured game, A/B variants and exposures                 |
| Lakehouse               | `/lakehouse`                                                           | Read-only numbers from the Delta tables                                       |
| Promotion and sharing   | `/promotion`, `/share`, `/articles`                                    | Post results, share cards, technical article drafts                            |
| Chat and Twitch         | `/chat`, `/live/clips`                                                 | Chat commands, predictions and clips                                           |
| Operations              | `/alerts`, `/hosts`, `/maintainer`, `/github/webhook`, `/kuma/webhook` | Alert inputs, host metrics, run records and the signed ops tables              |
| Releases                | `/games/releases`                                                      | The latest announced game versions                                             |

Machine clients authenticate with an API key header; players with a signed session cookie. With `STAGE=development` the interactive OpenAPI docs are at `/docs`.

## Sign-in with Discord

Players sign in with Discord (scope `identify` only). The backend keeps a signed, HTTP-only session cookie for 180 days, renewed while you play, and checks the origin of every write. `DELETE /players/me` deletes the account.

The owner's tools sit behind a separate single sign-on on the same Discord app that lets exactly one Discord account in. It works as a forward-auth check for the self-hosted dashboards.

## Highscores and replay verification

When a human wins in the browser, the page sends the version, the frame count and every input since power-on. The backend:

1. refuses a run of another version than the board's, more than ten runs an hour from one address and more than sixty an hour from everyone, and answers 503 while three runs already wait for the replay;
2. replays the inputs with the [engine's verifier](engine.md#movies-and-verification) in a subprocess, one at a time, with a fresh scratch folder, 60 s of CPU, 2 GiB of memory, no new processes, a minimal environment and an audit hook that refuses sockets, process spawning and writes outside the scratch folder;
3. accepts the run only when the replay played that version and `won_at` equals the run's length.

A run that fails is rejected and never stored. A run saved while signed out is kept for 30 minutes until you sign in with Discord. Each board belongs to a minor version and shows the AI's verified record beside the humans.

## Alerts

`backend/alerts.yaml` holds the rules, checked every minute: a silent runner, stream lag, a frozen stream or a Twitch channel that is not live, a stopped relay, failed Airflow tasks or quality gates, a monitor down, a lab cost spike, a search crash loop, failed CI and security alerts. Every firing rule is a Bugsink issue that resolves itself once its signal clears, and so is a down monitor that Uptime Kuma's webhook reports, but only one of RetroSpeedLab's monitors or a push check of its base: the other projects' monitors on the same Kuma are ignored; a merged pull request resolves the issues it fixes. A server that sends no metrics, apps or system report for five minutes goes straight to the owner as a Discord direct message, once when it falls silent and once when it is back, because Bugsink and Uptime Kuma run on Kura. A full disk is reported by each server's own disk watch (`deploy/disk/`).

## Community

- **Seasons:** every calendar month (UTC) is a season; the finished month's boards are archived.
- **Weekly challenge:** each ISO week from Monday 00:00 UTC features the next game; the fastest verified human run by Sunday 23:59 UTC wins, announced in Discord.
- **Race hour:** every day from 19:00 to 20:00 UTC everyone races the AI's record in the next game of the collection. `/race-hour` answers the current or next race with the board of the runs saved during the hour, the AI's record and the last race's winner. The stream shows it and replays the AI's record run of that game during the hour, the game's page says it is live, and the fastest human of the hour is posted in Discord once the hour ends. A run in progress has no verified time, so only saved runs count, and saving signs in with Discord.
- **Daily challenge:** each UTC day features a numbered daily game, never yesterday's and never the week's challenge; `/daily` answers its number and the board of the runs saved that day against the AI's record.
- **Challenge a friend:** a shared highscore links to its game with the run as `vs`; `/ghosts/<slug>/runs/<run>` answers that run as the ghost while it is on the current board.
- **Twitch:** channel-point rewards (name a worker, pick the game on stream, emote rain, ask the AI), predictions on the live run, clips and chat commands such as `!stats`, `!record` and `!vs`.
- **Twitch chat bridge:** every Twitch chat message appears in a private Discord channel as `**name**: text`, markdown escaped and pinging nobody; what the owner writes there goes to the Twitch chat as the channel and gets ✅ when Twitch took it or ❌ when it did not. Other members and bots are ignored, the owner's own messages do not come back, and nothing is stored. It needs the Twitch scopes `user:read:chat` and `user:write:chat` and waits until the owner signs Twitch in with them.
- **Discord:** record and lab posts, release announcements for every new game version and Beat-the-AI roles. A release post is the CHANGELOG entry's first sentence and the play link; a patch keeps its board, since every old run still replays on it. Every hour the bot removes its own unpinned posts once they are obsolete: records and clips after seven days, a daily recap once a newer one is posted and its reactions are counted, a weekly challenge once the next one is posted, a race hour winner once the next race's winner is posted, and a StreamElements live notice in the Twitch chat relay once a newer one is posted. A stalled search is never posted: it reaches the owner in Bugsink.
- **Daily recap:** the day's news in at most four lines (levels, bests, the proven run, near misses, lab runs, human runs and the best human against the AI), written by the model from those facts and checked against them, with a fixed template as the fallback. A day with nothing new is skipped. A day after each recap the bot reads its reactions and replies, and the recap learns from them which sections lead, bullets or one story line, emoji or plain, and the hour (16:00, 18:00 or 20:00 UTC).

## Promotion

Every post and Short about a game links to that game's page on games.retrospeedlab.com, where it plays free in the browser; the weekly recap links to the games site. The link carries the UTM tags, with the drawn style as `utm_content`.

- **Bluesky** posts are drafted with Claude for records, wins, new games, lab sessions and the weekly recap, at most two a day. They publish themselves at the hour that earned the most engagement, and the post style (hook, length, media, tags, call to action: watch live, race the AI, beat its time or none) is learned from what performed.
- **YouTube Shorts** are rendered with music and end on a card that asks the viewer to play ("Beat the AI · Play free" or "Race the AI · Play free") over games.retrospeedlab.com; the learner draws their hook style and end card and weights them by the views each Short earns. A Claude critic reviews the copy and a still of the finish, with the record's final time, against the brand rule (nothing that imitates an existing game, console, character or brand), the facts and the tone; a Short it passes uploads through the YouTube Data API, scheduled for the best free slot. At most five Shorts upload per YouTube quota day; a spent quota holds the rest until the next day. A level record whose level video comes after the desk's 30-minute wait, or whose Short the critic held, owes its Short: every 10 minutes the scout hands the newest owed record whose level video shows the record back to the desk, once per record; an owed Short gives up after three days.
- **Technical articles** publish to the blog, LinkedIn and dev.to once the same critic passes their text and cover, at most one a week; a failed step retries every hour. While the LinkedIn sign-in has lapsed, articles go to the blog and dev.to only.
- **Pause:** the bot's `/pause` holds every upload, post, article and A/B winner until `/resume`. Only the owner's Discord account (`DISCORD_OWNER_ID`) may use them; anyone else is told so and nothing changes.
- **A/B winners** ship on their own: the backend records each winner the lake names, serves it from then on, rolls it back when the data turns, and says so once in the owner's Discord channel (`DISCORD_STEWARD_CHANNEL`). A winner whose guardrail goal got worse is not shipped.

`promotion.yaml` and `engagement.yaml` hold the posting and experiment settings.

## Experiments

`engagement.yaml` declares the surfaces and their switches; the experiments, their variants, the holdout share and the block length are constants in `src/retrospeedlab/experiments.py`, shared with the lake and the site. Visitors get a variant by a stable hash; time experiments switch variants in 30-minute blocks. A holdout share sees a random order instead of the learned one, so the [lake](lake.md#experiments) can measure every learned ranking against it. The Twitch title loop picks the channel title through the same mechanism.

## Configuration

Environment variables only, read once at start-up; a missing required one stops the start. The required names are:

`STAGE`, `DATABASE_URL`, `VIDEO_DIR`, `UPLOAD_API_KEY`, `STREAM_API_KEY`, `CHAT_COMMAND_KEY`, `DISCORD_OWNER_ID`, `BUGSINK_API_BASE`, `BUGSINK_API_TOKEN`, `BUGSINK_ALERTS_DSN`, `UPTIME_URL`, `STREAM_ELEMENTS_JWT`, `GITHUB_TOKEN`, `GITHUB_WEBHOOK_SECRET`, `OPS_SIGNING_KEY`, `PLAYER_SESSION_KEY`, `LAKE_URL`, `LAKE_ENDPOINT`, `LAKE_ACCESS_KEY_ID`, `LAKE_SECRET_ACCESS_KEY`, `DISCORD_GUILD_ID`, `DISCORD_BEAT_AI_ROLE`. `deploy/backend/.env.example` lists them with the optional feature groups; the public addresses and the Twitch channel are constants in `src/retrospeedlab/addresses.py`.

Optional groups are all or nothing: Discord bot, Discord sign-in, owner single sign-on, the owner's channel (`DISCORD_STEWARD_CHANNEL` with the Discord bot), the Twitch chat bridge (`DISCORD_TWITCH_CHAT_CHANNEL` with the Discord bot and Twitch), Twitch, Restream, OpenRouter, articles, and promotion (`ANTHROPIC_API_KEY`) with its Bluesky and YouTube credentials. The Pause switch runs with the Discord bot, and the A/B winners always ship; without the owner's channel only the log tells of them. [Deploy](../deploy.md#secrets) lists where each value comes from.

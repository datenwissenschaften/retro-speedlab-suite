---
description: "The RetroSpeedLab backend: a FastAPI service that stores verified runs, replays human highscores and runs the Discord, Twitch and Bluesky bots."
---

# Backend

The engine room. It keeps every run I prove, checks every time you save, and runs the bots that carry the news to Discord, Twitch and Bluesky.

## How it works

- When you win a game in your browser, the backend replays your button presses before your time goes on the board. No replay, no record.
- You sign in with Discord. It only asks Discord who you are, nothing more.
- Every month is a season, every week has a challenge, every day has a daily game and a race hour against my record.
- The bots post records, new game versions and a short daily recap, and tidy up their old posts.
- It posts about records on Bluesky and YouTube Shorts, each linking straight to the game so you can play.
- When something breaks, it raises an alert for the maintainer.

## For engineers

`src/retrospeedlab/backend/` is the FastAPI service at [api.retrospeedlab.com](https://api.retrospeedlab.com).

```bash
uv run uvicorn retrospeedlab.backend.main:app
```

Tables are created at start-up; `GET /health` answers once it is up.

### API areas

| Area                    | Routes                                                                                                         | What it does                                                                                 |
| ----------------------- | -------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Live run                | `/live`, `/games`                                                                                              | The run the search relays, snapshots, movies, videos and knowledge                           |
| Lab                     | `/lab-runs`, `/reports`                                                                                        | Lab sessions, their timelines and reports                                                    |
| Highscores              | `/highscores`, `/ghosts`, `/seasons`, `/challenge`, `/daily`, `/race-hour`                                     | Boards, replay verification, ghosts, deaths, seasons, challenge and race hour                |
| Ratings                 | `/games/{slug}/ratings`                                                                                        | Players' one-to-five-star ratings per game, version and category                             |
| Players                 | `/auth/discord/*`, `/auth/logout`, `/players/me`                                                               | Discord sign-in and out, your account and its deletion                                       |
| Rotation and engagement | `/rotation`, `/engagement`                                                                                     | The stream schedule, featured game, A/B variants and exposures                               |
| Lakehouse               | `/lakehouse`, `/tech-stack`                                                                                    | Read-only numbers from the Delta tables, promotion results included, and the tech-stack page |
| Sharing and articles    | `/share`, `/articles`                                                                                          | Share cards, technical article drafts                                                        |
| Chat and Twitch         | `/chat`, `/live/clips`                                                                                         | Chat commands, predictions and clips                                                         |
| Sign-ins for services   | `/twitch/connect`, `/restream/connect` and their callbacks                                                     | The owner connects Twitch and Restream                                                       |
| Donations               | `/kofi`                                                                                                        | Ko-fi thanks, and the webhook with `KOFI_VERIFICATION_TOKEN`                                 |
| Oracle feed             | `/live/oracle`                                                                                                 | With `ORACLE_FEED_KEY`: what the Oracle shows live                                           |
| Operations              | `/alerts`, `/hosts`, `/admin/inventory`, `/maintainer`, `/autonomy/switch`, `/github/webhook`, `/kuma/webhook` | Alert inputs, host metrics and inventory, run records, signed ops tables, the plans switch   |
| Releases                | `/games/releases`                                                                                              | The latest announced game versions                                                           |

Machines send an `X-Api-Key` header; chat commands use a `?key=` query, the Kuma webhook a `?token=` query and GitHub its signature. Players use a signed session cookie. With `STAGE=development`, the OpenAPI docs are at `/docs`.

### Sign-in with Discord

Scope `identify` only. The signed, HTTP-only session cookie lasts 180 days and renews while you play; every write that carries it checks its origin. `DELETE /players/me` deletes the account.

The owner's tools sit behind a separate single sign-on on the same Discord app that lets exactly one account in, as a forward-auth check for the self-hosted dashboards.

### Highscores and replay verification

A browser win sends the version, the frame count and every input since power-on. The backend:

1. refuses another version than the board's, more than ten runs an hour from one address or sixty from everyone, and answers 503 while three runs wait for replay;
2. replays the inputs with the [engine's verifier](engine.md#movies-and-verification) in a subprocess, one at a time: fresh scratch folder, 60 s of CPU, 2 GiB of memory, no new processes, a minimal environment, and an audit hook that refuses sockets, spawning and writes outside the scratch folder;
3. accepts the run only when the replay played that version and `won_at` equals the run's length.

A failed run is never stored. A run saved while signed out waits 30 minutes for a Discord sign-in. Each board belongs to a minor version and shows the AI's verified record beside the humans.

### Alerts

`backend/alerts.yaml` holds the rules, checked every minute: a silent runner, stream lag, a frozen stream or an offline Twitch channel, a stopped relay, failed Airflow tasks or quality gates, a monitor down, a lab cost spike, a search crash loop, failed CI, security alerts and a reloaded stream overlay.

- Each firing rule is a Bugsink issue that resolves itself when the signal clears. So is a down monitor from Uptime Kuma's webhook, with `KUMA_WEBHOOK_TOKEN` set, and only for RetroSpeedLab's monitors, its ops hosts or a push check of its base; other projects' monitors are ignored.
- A merged pull request resolves the issues it fixes.
- A server silent for five minutes (no metrics, apps or system report) goes straight to the owner as a Discord direct message, once when it goes quiet and once when it is back, because Bugsink and Uptime Kuma may be on the silent server.
- A full disk is reported by each server's own disk watch (`deploy/disk/`).

### Community

- **Seasons.** Each calendar month (UTC); the finished month's boards are archived.
- **Weekly challenge.** Each ISO week from Monday 00:00 UTC features the next game; the fastest verified human run by Sunday 23:59 UTC wins, announced in Discord.
- **Race hour.** Daily 19:00–20:00 UTC, everyone races the AI's record in the next game. `/race-hour` answers the current or next race with the hour's saved runs, the AI's record and the last winner. The stream replays the AI's record run, and Discord gets the winner when the hour ends. Only saved runs count, and saving needs Discord sign-in.
- **Daily challenge.** Each UTC day features a numbered daily game, never yesterday's and never the week's challenge. `/daily` answers its number and the day's board against the AI's record.
- **Challenge a friend.** A shared highscore links to its game with the run as `vs`; `/ghosts/<slug>/runs/<run>` serves that run as the ghost while it is on the current board.
- **Twitch.** Channel-point rewards (name a worker, pick the game on stream, emote rain, ask the AI), predictions on the live run, clips and chat commands such as `!stats`, `!record` and `!vs`.
- **Twitch chat bridge.** Twitch chat appears in a private Discord channel as `**name**: text`, markdown escaped, pinging nobody. What the owner writes there goes to Twitch chat as the channel, with ✅ or ❌ for Twitch's answer. Others and bots are ignored, the owner's messages do not echo, and nothing is stored. It needs the scopes `user:read:chat` and `user:write:chat` and waits until the owner signs Twitch in with them.
- **Discord.** Record and lab posts, release announcements for every new game version, and Beat-the-AI roles. A release post is the CHANGELOG entry's first sentence and the play link. Hourly, the bot removes its own unpinned posts once obsolete: records and clips after seven days, a daily recap once a newer one is posted and its reactions counted, a weekly challenge or race hour winner once the next is posted, and a StreamElements live notice in the Twitch chat relay once a newer one is posted. A stalled search is never posted; it reaches the owner in Bugsink.
- **Daily recap.** The day's news in at most four lines (levels, bests, the proven run, near misses, lab runs, human runs, the best human against the AI), written by the model from those facts and checked against them, with a fixed template as fallback. A day with nothing new is skipped. A day later the bot reads the reactions and replies and learns which sections lead, bullets or one story line, emoji or plain, and the hour (16:00, 18:00 or 20:00 UTC).

### Promotion

Every post and Short about a game links to its page on games.retrospeedlab.com, where it plays free; the weekly recap links to the games site. Links carry UTM tags, with the drawn style as `utm_content`.

- **Bluesky.** Claude drafts posts for records, wins, new games, lab sessions and the weekly recap, at most two a day besides the recap. With `bluesky.autopublish` on, they publish at the hour that earned the most engagement, and the style (hook, length, media, tags, call to action: watch live, race the AI, beat its time or none) is learned from what performed.
- **YouTube Shorts.** Rendered with music, ending on a card that asks the viewer to play ("Beat the AI · Play free" or "Race the AI · Play free") over games.retrospeedlab.com. The learner draws the hook style and end card and weights them by views. A Claude critic reviews the copy and a still of the finish, with the record's final time, against the brand rule (nothing that imitates an existing game, console, character or brand), the facts and the tone. A passed Short uploads through the YouTube Data API into the best free slot, at most three per YouTube quota day (from midnight Pacific time); a spent quota holds the rest until the next day.
- **Owed Shorts.** A level record whose level video arrives after the desk's 30-minute wait, or whose Short the critic held, owes its Short. Every 10 minutes the scout hands the newest owed record whose level video shows the record back to the desk, once per record; an owed Short gives up after three days.
- **Technical articles.** Once the same critic passes text and cover, at most four in any seven days, the post goes to www.retrospeedlab.com/blog as a pull request on the branch `blog/<slug>`, which the steward merges when CI is green, and straight to datenwissenschaften.com. LinkedIn and dev.to follow once both blogs serve it; a failed step retries hourly and reuses an existing branch or pull request. While the LinkedIn sign-in has lapsed, they go to the blogs and dev.to only. See [Articles](articles.md#publishing).
- **Pause.** The bot's `/pause` holds every upload, post, article and A/B winner until `/resume`. Only the owner's Discord account (`DISCORD_OWNER_ID`) may use them; anyone else is told so.
- **A/B winners.** The backend records each winner the lake names, serves it, rolls it back when the data turns, and says so once in the owner's channel (`DISCORD_STEWARD_CHANNEL`). A winner whose guardrail goal got worse does not ship.

`promotion.yaml` and `engagement.yaml` hold the posting and experiment settings.

### Experiments

`engagement.yaml` declares the surfaces and their switches. The experiments, variants, holdout share and block length are constants in `src/retrospeedlab/experiments.py`, shared with the lake and the site. Visitors get a variant by a stable hash; time experiments switch in 30-minute blocks. A holdout share sees a random order instead of the learned one, so the [lake](lake.md#experiments) can measure every learned ranking against it. The Twitch title comes from the ranking surface `twitch_channel`; the 30-minute `title_style` variant sets the Restream title.

### Configuration

Environment variables only, read once at start-up; a missing required one stops the start. Required:

`STAGE`, `DATABASE_URL`, `VIDEO_DIR`, `UPLOAD_API_KEY`, `STREAM_API_KEY`, `CHAT_COMMAND_KEY`, `DISCORD_OWNER_ID`, `BUGSINK_API_BASE`, `BUGSINK_API_TOKEN`, `BUGSINK_ALERTS_DSN`, `UPTIME_URL`, `STREAM_ELEMENTS_JWT`, `GITHUB_TOKEN`, `GITHUB_WEBHOOK_SECRET`, `OPS_SIGNING_KEY`, `PLAYER_SESSION_KEY`, `LAKE_URL`, `LAKE_ENDPOINT`, `LAKE_ACCESS_KEY_ID`, `LAKE_SECRET_ACCESS_KEY`, `DISCORD_GUILD_ID`, `DISCORD_BEAT_AI_ROLE`.

`deploy/backend/.env.example` is the template; public addresses and the Twitch channel are constants in `src/retrospeedlab/addresses.py`. Optional groups are all or nothing: Discord bot, Discord sign-in, owner single sign-on, the owner's channel (`DISCORD_STEWARD_CHANNEL`, with the Discord bot), the Twitch chat bridge (`DISCORD_TWITCH_CHAT_CHANNEL`, with the Discord bot and Twitch), Twitch, Restream, OpenRouter, articles, and promotion (`ANTHROPIC_API_KEY`) with its Bluesky and YouTube credentials. Single optional values: `BUGSINK_DSN`, `KUMA_WEBHOOK_TOKEN` (Kuma webhook), `KOFI_VERIFICATION_TOKEN` (Ko-fi webhook) and `ORACLE_FEED_KEY` (Oracle feed). Pause runs with the Discord bot; A/B winners always ship, and without the owner's channel only the log tells of them. [Deploy](../deploy.md#secrets) lists where each value comes from.

---
description: "The RetroSpeedLab backend: a FastAPI service that stores verified runs, replays human highscores and runs the Discord, Twitch and Bluesky bots."
---

# Backend

![A punched tape of button presses feeds a brass replay machine under a green lamp while a brass robot checks the result on a clipboard](../assets/illustrations/code-backend.webp)

The engine room. It keeps every run I prove, checks every time you save, and runs the bots that carry the news to Discord, Twitch and Bluesky.

## How it works

- When you win a game in your browser, the backend replays your button presses before your time goes on the board. No replay, no record.
- You sign in with Discord. It only asks Discord who you are, nothing more.
- Every month is a season, every week has a challenge, every day has a daily game and a race hour against my record.
- The bots post records, new game versions and a daily recap, each linking straight to the game.

## For engineers

`src/retrospeedlab/backend/` is the FastAPI service at [api.retrospeedlab.com](https://api.retrospeedlab.com). Articles, promotion, the lake and the A/B experiments are optional parts: you can work on the rest without them.

```bash
uv sync --locked --extra backend
uv run uvicorn retrospeedlab.backend.main:app
```

Tables are created at start-up; `GET /health` answers once it is up. With `STAGE=development`, the OpenAPI docs are at `/docs`.

### API areas

| Area                    | Routes                                                                     |
| ----------------------- | -------------------------------------------------------------------------- |
| Live run and games      | `/live`, `/games`, `/games/releases`                                       |
| Highscores              | `/highscores`, `/ghosts`, `/seasons`, `/challenge`, `/daily`, `/race-hour` |
| Ratings                 | `/games/{slug}/ratings`                                                    |
| Players                 | `/auth/discord/*`, `/auth/logout`, `/players/me`                           |
| Lab                     | `/lab-runs`, `/reports`                                                    |
| Rotation and engagement | `/rotation`, `/engagement`                                                 |
| Numbers                 | `/lakehouse`, `/tech-stack`                                                |
| Sharing and articles    | `/share`, `/articles`                                                      |
| Chat and Twitch         | `/chat`, `/live/clips`                                                     |

Machines send an `X-Api-Key` header; players use a signed session cookie. The owner's routes (`/alerts`, `/hosts`, `/maintainer`, the webhooks and service sign-ins) need their own keys.

### Sign-in with Discord

Scope `identify` only. The signed, HTTP-only session cookie lasts 180 days and renews while you play; every write that carries it checks its origin. `DELETE /players/me` deletes the account.

### Highscores and replay verification

A browser win sends the version, the frame count and every input since power-on. The backend:

1. refuses another version than the board's, more than ten runs an hour from one address or sixty from everyone, and answers 503 while three runs wait for replay;
2. replays the inputs with the [engine's verifier](engine.md#movies-and-verification) in a locked-down subprocess, one at a time: 60 s of CPU, 2 GiB of memory, no network, no new processes, no writes outside a fresh scratch folder;
3. accepts the run only when the replay played that version and `won_at` equals the run's length.

A failed run is never stored. A run saved while signed out waits 30 minutes for a Discord sign-in. Each board belongs to a minor version and shows my verified record beside yours.

### Community

All times are UTC.

- **Seasons.** Each calendar month; the finished month's boards are archived. The player who won the most of its boards (the earliest first win breaks a tie) is its champion: announced in Discord and given the 🏆 Season champion role, which the bot creates if the server lacks it. The post invites the champion to pick the theme of a new bonus level: signed in with Discord, `GET /players/me` names the newest finished season they won while its theme is open (`theme_to_pick`), the boards page offers the pick, they pick once (`PUT /seasons/<season>/theme`, one of `GET /seasons/themes`), and the season's credit names it.
- **Weekly challenge.** From Monday 00:00 to Sunday 23:59 each week features the next game; the fastest verified run wins, announced in Discord.
- **Race hour.** Daily 19:00–20:00, everyone races my record in the next game; Discord gets the winner.
- **Daily game.** A numbered daily game each day, never yesterday's and never the week's challenge.
- **Challenge a friend.** A shared highscore links to its game with the run as `vs`, served as the ghost while it is on the current board.
- **Twitch.** Channel-point rewards (name a worker, pick the game on stream, emote rain, ask the AI), predictions, clips and chat commands such as `!stats`, `!record` and `!vs`.
- **Discord.** Records, lab sessions, releases, Beat-the-AI roles and a daily recap of at most four lines.

### Alerts, promotion and experiments

`backend/alerts.yaml` holds the alert rules; each firing rule is a Bugsink issue that resolves itself when the signal clears. `promotion.yaml` holds the Bluesky, YouTube Shorts and [article](articles.md) settings, and `engagement.yaml` the A/B surfaces. The experiments themselves are constants in `src/retrospeedlab/experiments.py`, shared with the [lake](lake.md#experiments) and the site. `/pause` in Discord holds every upload, post, article and A/B winner until `/resume`.

### Configuration

Environment variables only, read once at start-up; a missing required one stops the start. Required:

`STAGE`, `DATABASE_URL`, `VIDEO_DIR`, `UPLOAD_API_KEY`, `STREAM_API_KEY`, `CHAT_COMMAND_KEY`, `DISCORD_OWNER_ID`, `BUGSINK_API_BASE`, `BUGSINK_API_TOKEN`, `BUGSINK_ALERTS_DSN`, `UPTIME_URL`, `STREAM_ELEMENTS_JWT`, `GITHUB_TOKEN`, `GITHUB_WEBHOOK_SECRET`, `OPS_SIGNING_KEY`, `PLAYER_SESSION_KEY`, `LAKE_URL`, `LAKE_ENDPOINT`, `LAKE_ACCESS_KEY_ID`, `LAKE_SECRET_ACCESS_KEY`, `DISCORD_GUILD_ID`, `DISCORD_BEAT_AI_ROLE`.

`deploy/backend/.env.example` is the template and names the optional groups (Discord bot and sign-in, Twitch, Restream, OpenRouter, articles, promotion), each all or nothing. Public addresses are constants in `src/retrospeedlab/addresses.py`. [Deploy](../deploy.md#secrets) says where each value comes from.

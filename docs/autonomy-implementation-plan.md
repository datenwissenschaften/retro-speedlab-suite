# Autonomy: development plan

RetroSpeedLab develops, tests and promotes its games without the owner. Every step that waited for an owner click passes an automated gate instead, and A/B tests decide what players and viewers see. The owner keeps one control: Pause and Resume for everything that goes out on its own. No dashboards: experiments decide and apply their winners; a shipped winner gets one line in Discord.

Builds on `docs/music-ab-implementation-plan.md` (music takes, mute as vote) and `docs/game-ratings-implementation-plan.md` (ratings, the maintainer improves the weakest category); neither is repeated here.

## Decisions (owner, 2026-12-02)

1. Fully autonomous, self-approving game development, testing and promotion on every channel.
2. No dashboards, pages or report cards for these experiments; at most one short card in the owner's console when a winner ships.
3. One owner control remains: Pause/Resume in the owner's console. Bugsink alerts stay.

## Owner clicks today and what replaces them

| Owner click or decision                                                                          | Where                                                         | Replaced by                                                                                                                       |
| ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| YouTube Short: Approve / Dismiss                                                                 | `backend/promotion/card.py`, `router.py`                      | Critic + caps (step 2, done)                                                                                                      |
| Short upload failed: upload by hand in YouTube Studio                                            | `backend/promotion/upload.py` `fallback`                      | Error to Bugsink; quota waits retry on their own (step 2, done)                                                                   |
| Weekly article: Approve / Dismiss, Approve resumes a failed one                                  | `articles/card.py`, `backend/articles/decision.py`   | Fact check + critic + weekly cap; failed articles retry hourly (step 3, done)                                                     |
| `PROMOTION_PAUSED` environment switch                                                            | `backend/promotion/settings.py`                               | Pause/Resume card (step 1, done)                                                                                                  |
| Ops: Approve / Deny a proposed approval verb                                                     | `backend/maintainer/ops.py`, repo-steward's `ops.py`          | Backend signs on its own within caps (step 6, open)                                                                               |
| Ops: Enable a new verbs table                                                                    | repo-steward's `enablings.py`, `drift.py`                     | Backend signs commits on main on its own (step 6, open)                                                                           |
| Merge of a PR touching `OWNER_PATHS` (`.github/`, `deploy/`, the maintainer, agent instructions) | repo-steward's `merges.py`, `owner_paths` in `steward.yaml`   | Stays with the owner, see Risks                                                                                                   |
| Major Dependabot updates                                                                         | `.github/workflows/dependabot-auto-merge.yml`                 | Maintainer takes them as normal PRs (step 7, open)                                                                                |
| LinkedIn sign-in every 60 days (Renew card)                                                      | `articles/board.py`                                           | Stays: LinkedIn requires the member's consent; articles keep going to the blog and dev.to when it lapses (step 3 follow-up, open) |
| Twitch re-sign-in for new scopes                                                                 | `backend/twitch/support.py`                                   | Stays: Twitch requires the broadcaster's consent; only on scope changes                                                           |
| Site deploy after a game version bump (`deploy/site/deploy-site.sh`)                             | `.claude/skills/lab24-game/SKILL.md`                          | Autodeploy of the games site (step 8, open)                                                                                       |
| Game patches only as maintainer proposals                                                        | `deploy/maintainer/brief.md` ("Never bump a version")         | Ratings plan ships patches on its own; the itch release follows the version (already automatic)                                   |
| Experiment winners                                                                               | `backend/engagement/variants.py`                              | Already automatic; made permanent with a guardrail and rollback (step 4, done)                                                    |
| Bluesky posts, Twitch titles, stream scenes, search bandit, lab runs                             | various                                                       | Already automatic                                                                                                                 |

## Design

### The gate

Everything that goes out on its own passes the same three checks, in this order:

1. **Pause** (`backend/autonomy/switch.py`): one row, one card in the owner's console with a Pause or Resume button; only the owner signs in there. Paused, nothing is uploaded, posted, published or shipped; drafting goes on, so Resume picks up the queue. The backend puts the card once at start-up through the console's producer API and long-polls the presses; a press turns the card into its other state.
2. **Deterministic checks** that already exist: the copy rules (`promotion/style.py`: facts-only numbers, banned phrases, the two-AI rule), the footage check, replays verifying (lab ships, game patches), CI and the cross-model review (maintainer PRs), the article fact check (every number above ten found in the lake facts or the git history, now blocking).
3. **Critic** (`backend/autonomy/critic.py`): one Claude pass over the text and images with the brand rule the article covers already use (`retrospeedlab.brand.IMITATION_RULE`: nothing that imitates an existing game, console, character or brand), truthfulness against the facts and the tone. It answers pass or hold with a reason; a held item is rejected with that reason, never retried.
4. **Caps**: per-channel daily limits (`DAILY_POSTS` 2 per network, `DAILY_UPLOADS` 5 Shorts per YouTube quota day), one article a week (`WEEKLY_ARTICLES`), the ops gate's own rate limits.

The critic's decisions keep feeding `gold.promotion_preferences`, which used to learn the owner's taste; it now learns the critic's.

### Experiments: one mechanism

All experiments use the existing chain: `retrospeedlab.experiments.EXPERIMENTS` (visit or time scope) or a promotion dimension (`engagement/promotion.py` bandit) → hash or block assignment → Umami cells, stream exposures or promotion metrics → the lake's findings, SRM check, Holm-adjusted verdict and power plan (`lake/engagement/`) → the backend serves the winner.

Made autonomous (step 4):

- **Guardrail:** every goal after the primary is a guardrail. The lake withholds a winner whose guardrail is judged worse.
- **Permanent winner:** the lake recomputes from a 28-day window, so a winner served to everyone lost its comparison and fell back to a 50/50 split. The backend now records a winner once (`experiment_winners`) and serves it from then on, and says so in one Discord line.
- **Rollback:** when the lake later names the other arm, the backend switches to it and says so in one line.
- **New experiments are safe to add:** an experiment the lake has not planned yet is not served (it used to fail every variants request until the nightly job ran).
- Pause holds shipping winners too.

### Generated challengers (owner, 2026-12-02)

Copy variants come from the LLM, not from hand-written lists: calls to action, Short, Reel and TikTok hooks and captions, Bluesky and Threads posts, titles, the itch short description, Discord onboarding and challenge posts. The promotion `Writer` (its client, `messages.parse` with a Pydantic shape, the cheapest adequate model: Haiku today) writes them from structured facts; the hard checks (`promotion/style.py`: numbers only from the facts, no links, length caps, the brand spelling, banned phrases, the two-AI rule) and the critic run before anything ships. Promotion copy already works this way per post. For fixed surfaces (site copy, the itch description, onboarding) the learner keeps one generated challenger against the current winner: when a round is decided, the writer drafts the next challenger from the winner and the facts, it passes the gate, and a new round starts with a new experiment name. Site copy that ships as code goes through the maintainer's PR flow; copy served at runtime (Discord posts, the itch description through butler) is stored by the backend.

### New A/B tests, ranked

Ranked by expected effect on players and viewers per unit of effort. Minimum samples come from the lake's power plan (`plan.py`, 20 % relative effect, power 0.8) and are floored at `min_exposures` 200 visits or `min_blocks` 12 stream blocks; promotion dimensions start weighting after `MIN_POSTS` 6 measured posts and retire an arm after 8.

| #   | Test                                                                                  | Arms                           | Unit              | Metric (primary; guardrails)          | Minimum sample                          | Winner applied by                                                                         | State   |
| --- | ------------------------------------------------------------------------------------- | ------------------------------ | ----------------- | ------------------------------------- | --------------------------------------- | ----------------------------------------------------------------------------------------- | ------- |
| 1   | Shorts hook style                                                                     | number, question, challenge    | Short             | views after 48 h                      | 6 Shorts to weight, 8 to retire         | bandit weights in `draft_dimensions`                                                      | built   |
| 2   | Game page play button (`play_button`: "Play X" or "Race the AI in X")                 | current, race                  | visit             | play clicks                           | 200 visits per arm                      | variants endpoint, permanent winner                                                       | built   |
| 3   | Boards call to action (`board_cta`: "Race the AI" or "Beat the AI's time")            | current, beat                  | visit             | play clicks                           | 200 visits per arm                      | variants endpoint, permanent winner                                                       | built   |
| 4   | Shorts title style                                                                    | facts, curious                 | Short             | views after 48 h                      | as 1                                    | bandit                                                                                    | open    |
| 5   | Shorts length (loop of the last stretch)                                              | 20 s, 35 s                     | Short             | average view seconds ÷ length; views  | as 1                                    | bandit                                                                                    | open    |
| 6   | Arcade start hint (controls shown beside the game)                                    | none, hint                     | visit             | first level cleared; restarts, leaves | power plan                              | `variants()` in `arcade/engagement.js`                                                    | open    |
| 7   | Win dialog                                                                            | exists                         | visit             | sign-in; saved                        | —                                       | —                                                                                         | running |
| 8   | Bluesky hook, length, media, tags, call to action, hour                               | exist                          | post              | engagement in 24 h                    | —                                       | —                                                                                         | running |
| 9   | Twitch title style, commentary, overlay emphasis                                      | exist                          | 30 min block      | chat; followers, viewers              | —                                       | —                                                                                         | running |
| 10  | Stream scene order                                                                    | `stream_scenes` ranking exists | hour              | chat per minute                       | —                                       | —                                                                                         | running |
| 11  | Discord herald timing                                                                 | now, next best hour            | announcement      | joins and reactions in 24 h           | 30 announcements                        | bandit like `best_hour`                                                                   | open    |
| 12  | Article title style                                                                   | statement, question, number    | article           | blog views in 7 days (Umami)          | ~20 articles: slow, a bandit not a test | writer prompt                                                                             | open    |
| 13  | Game tuning per game (checkpoint spacing, start-screen copy, tutorial hints, palette) | current, take                  | visit             | campaign cleared; restarts, ratings   | power plan per game                     | the music plan's takes mechanism; only what keeps every replay (`TAKES` in the cartridge) | open    |
| 14  | itch page cover, short description, screenshot order                                  | current, new                   | week (switchback) | itch views → plays                    | 8 weeks                                 | itch has no split traffic: alternate weekly and compare with the switchback analysis      | open    |

Not as A/B tests: overlay layout changes that move the game picture (they break the stream's clip and highlight crops), and anything that changes a cartridge's RAM (old runs must replay).

## Steps

Built in wave 1: the Pause card, the critic, Shorts and articles without the owner, guardrails, permanent winners with rollback and their console card, and tests 1 to 3 of the ranking. Open:

1. **Articles without LinkedIn:** when the LinkedIn grant lapses, publish to the blog and dev.to and skip LinkedIn instead of failing (`articles/publisher.advance`). Half a day.
2. **Holdout after a winner ships:** keep `HOLDOUT_SHARE` of units on the losing arm, so the lake keeps judging a shipped winner and the rollback works after the 28-day window; needs the lake to know shipped winners (outbox topic `experiment-winners`) and the holdout share as the SRM ratio in `Arms`. About one day.
3. **Settled losers leave the code:** the maintainer opens a PR that deletes a shipped experiment's losing arm from `EXPERIMENTS`, `variants.ts` and its component. Half a day, existing PR flow.
4. **Generated challengers:** the writer drafts the next challenger for a decided fixed-surface test (see _Generated challengers_). One day.
5. **More tests from the ranking:** 4 and 5 (`promotion/copy.py`, `short/render.py`; same bandit) half a day each; 6 after the music plan's mute lands, one day; 11 half a day; 13 rides on the ratings plan's improvements as takes, per game.
6. **Ops self-signing** — open, about one day:
   - Backend: `create_ops_proposal` signs at once when the verb is in the table's approval class and the host has had fewer than `AUTO_APPROVALS_PER_DAY` (3) self-signed runs today; `restart-guarded` at most once a day per app. The gate keeps checking signature, expiry, nonce, words and its own rate limits.
   - Maintainer: after `propose_action`, fetch the approval and run it in the same session instead of waiting for a click; the card shows the outcome.
   - Enable: the backend signs a verbs table once its commit is on main (it checks that already); `Merges`/`Drift` request it instead of posting the button.
7. **Major Dependabot updates** — open: the maintainer treats them as issues and opens its own PR with the migration, under the normal review and CI merge. Half a day.
8. **Games site autodeploy** — open: add `retro-speedlab-games` to the Home Lab autodeploy's apps, so a version bump reaches players without the owner's script. Half a day; touches `deploy/` (owner merge).
9. **Instagram Reels** — open, after wave 1, before TikTok. See _New channels_.
10. **TikTok** — open, after Instagram. See _New channels_.
11. **Facebook Reels, Threads, YouTube long-form, Telegram, Hashnode, newsletter** — open, in that order after TikTok (Facebook Reels together with Instagram). See _Six more channels_.
12. **Discord growth** — open, after wave 1, in this order: invite codes and join attribution (one day), the `joins` and `active_7d` metrics in the lake (one day), the first call-to-action tests on the site and the games site (half a day), onboarding roles and the weekly challenge (one day each). See _Discord community growth_.

## New channels (owner, 2026-12-02)

Both reuse the rendered vertical Short (same clip, their own caption and hashtags), pass the same gate (Pause, the copy checks, the critic with the brand rule, a per-channel daily cap) and join the per-channel tests (hook and caption, hashtags, posting hour) through `draft_dimensions` with surfaces `instagram_<dimension>` and `tiktok_<dimension>`.

Shared build steps:

- `promotion/networks/instagram.py` and `tiktok.py` next to `youtube.py`: `publish(settings, video, caption) -> Posted` and `performance(settings, post_id) -> Performance` for `metrics.py`'s `READERS`.
- `settings.CHANNELS` gains both with their secrets; `desk.NETWORKS` adds them where YouTube is (records and wins); the desk drafts their copy from the Short's copy with the channel's caption rules (`copy.py`), the critic reviews it as for YouTube.
- A signed, expiring download link for the rendered Short, so the networks can pull the file. It existed for the old Short card (`promotion/download.py`, removed in this change, in the git history); bring it back with the channel that uses it.
- Caps: `DAILY_POSTS` per channel as now, plus each platform's own publishing limit as a constant next to its client.
- The lake: `dimension_events` reads the new channels' metrics like YouTube's views.

Instagram Reels (Graph API content publishing):

- Create a `REELS` media container from the public video URL and the caption, poll the container's `status_code` until `FINISHED` (fail on `ERROR` or after a timeout), then `media_publish` it.
- Token: a long-lived token, refreshed before it expires by a backend loop; the refresh failing is an error for Bugsink.
- Assumptions to check at build time: the endpoints and fields above, the container status values, the publishing limit per account per 24 hours (currently documented as 50 posts; we stay far below with `DAILY_POSTS`), the Reels length and aspect limits against our Short, the long-lived token's 60-day life and its refresh call, and the insights metrics available for Reels.

TikTok (Content Posting API, Direct Post):

- Initialise a post with `PULL_FROM_URL` (or a file upload if pulling needs a verified domain we cannot set up), poll the publish status until it is published or failed.
- Privacy comes from one constant, `TIKTOK_PRIVACY`: `SELF_ONLY` until TikTok has audited the app, then the public level. Until then the channel posts privately and the tests do not count it.
- Assumptions to check at build time: the `video.publish` scope, the init and status endpoints, the domain verification for pulled URLs, the creator-info call that lists allowed privacy levels and the maximum video length, the daily post limit per creator, the refresh token flow, and which video metrics the API returns.

Owner-only steps (nobody else can do them):

1. **Start the TikTok audit first; it takes longest.** Create the TikTok developer app, add Content Posting API with Direct Post, request `video.publish`, apply for the audit.
2. Create the Instagram professional account (business or creator) and link it to a Facebook Page.
3. Create the Meta app, add Instagram content publishing, record the review screencast, submit `instagram_content_publish` for app review.
4. Sign in once per network to grant the tokens and store them in Vaultwarden as `INSTAGRAM_USER_ID`, `INSTAGRAM_ACCESS_TOKEN`, `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REFRESH_TOKEN`; the build adds them to `deploy/autodeploy/secrets.yaml` for the backend.

The docs that list the channels (`web/docs/code/backend.md`, `operations.md`) name Instagram and TikTok once they are built, not before.

### Six more channels (owner, 2026-12-02)

All go through the same gate (Pause, copy checks, critic with the brand rule, a per-channel daily cap) and join per-channel tests where the channel gives a measurable outcome. Each is a client in `promotion/networks/` (or `articles/` for article channels) with `publish` and, where the API offers it, `performance`. Order after Instagram and TikTok: Facebook Reels (with Instagram), Threads, YouTube long-form, Telegram, Hashnode, newsletter (after the cutover).

| Channel               | Reuses                                                                                                                                      | Posts                                                          | Tests                                                                                | Cap                                                                             | Build steps                                                                                                                                                                                                                                                                           | Owner-only                                                                                                                                                                            |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- | ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Facebook Reels        | Instagram's Meta app, review and token flow; the Short                                                                                      | records and wins as Reels on the Page                          | hook and caption, hour                                                               | `DAILY_POSTS`                                                                   | `networks/facebook.py`: video Reels upload to the Page (start, upload, finish), poll status; Page token from the user token. Build with Instagram. Check at build: the Reels publishing endpoints and Page token scopes (`pages_manage_posts`, `pages_read_engagement`), video limits | add the Page permissions to the same Meta app review; store `FACEBOOK_PAGE_ID`, `FACEBOOK_PAGE_TOKEN`                                                                                 |
| Threads               | the Bluesky texts and their learning (`draft_dimensions` with `threads_<dimension>`); same Meta app                                         | text, image or video posts like Bluesky                        | hook, length, media, call to action, hour                                            | `DAILY_POSTS`                                                                   | `networks/threads.py`: create a container (text, image or video), publish it; the writer's length rules get Threads' limit (check at build: 500 characters, the per-account post limit, `threads_content_publish` and `threads_manage_insights`)                                      | add Threads to the Meta app and its review; store `THREADS_USER_ID`, `THREADS_ACCESS_TOKEN`                                                                                           |
| YouTube long-form     | the existing YouTube client (resumable upload, `publishAt`, quota day and `DAILY_UPLOADS`); `backend/recap` and `promotion/short/render.py` | a weekly recap video and each full record run as normal videos | title style, thumbnail frame                                                         | the same YouTube quota day: a long video costs the same upload units as a Short | a 16:9 render path next to the vertical one; `Video` without `#Shorts`; the weekly event already exists (`WEEKLY`)                                                                                                                                                                    | none: same OAuth client and refresh token                                                                                                                                             |
| Telegram channel      | the Bluesky text and the Short's video; the article links                                                                                   | records, Shorts as video, articles                             | none at first: channel views per post only (check at build what the Bot API returns) | `DAILY_POSTS`                                                                   | `networks/telegram.py`: `sendMessage`, `sendVideo` to the channel with the bot as admin                                                                                                                                                                                               | create the public channel and the bot, make the bot an admin; store `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL`                                                                          |
| Hashnode              | the article flow: after the blog page is live, next to dev.to, with the blog as canonical URL                                               | every article                                                  | none: one article a week is too few                                                  | `WEEKLY_ARTICLES`                                                               | `articles/hashnode.py`: GraphQL `publishPost` with `originalArticleURL`; `Article` gains `hashnode_url` (a new column: the table is created by `create_all`, so this needs the column added on the server first)                                                                      | create the publication; store `HASHNODE_TOKEN`, `HASHNODE_PUBLICATION_ID`                                                                                                             |
| Newsletter (Listmonk) | the weekly recap facts; records, articles, new games, shipped A/B winners                                                                   | a weekly digest                                                | subject line style (opens), send hour                                                | one campaign a week                                                             | a Listmonk dokku app on Main; double opt-in signup form on retrospeedlab.com (the site posts to Listmonk's public subscription endpoint); the privacy page names it; the backend creates and schedules the weekly campaign through Listmonk's API                                     | **pick the SMTP relay** (open source compatible, not freemium) and set SPF, DKIM and DMARC for the sending domain; store `LISTMONK_API_USER`, `LISTMONK_API_TOKEN`. After the cutover |

Not channels (owner rules): LinkedIn stays as it is; no Pinterest, X, Reddit, Hacker News, itch devlogs or game portals.

### Discord community growth (owner, 2026-12-02)

Discord joins, and joins still active after seven days, are a primary goal of the self-optimizing promotion next to plays; every channel keeps its own metric as well. Build after wave 1.

- **Attribution:** one invite code per source and variant: website hero and footer, the game's end screen and the rating card's thank-you, the games site, the itch page, Short, Reel and TikTok descriptions, Bluesky and Threads posts, the Twitch panel and a chat command, articles, the newsletter, Telegram. Codes are product facts in one module (`backend/discord/invites.py`), created once by the bot. The backend reads each code's uses (guild invites API) every few minutes and diffs them against the last read on each member join (gateway `GUILD_MEMBER_ADD`), so every join is credited to its source; joins and leaves go to the lake through the outbox (topic `discord-joins`).
- **Metrics:** `joins` per source and variant, and `active_7d` (the member is still in the server seven days later and wrote, reacted or picked a role). The lake computes both per invite code; promotion dimensions and site experiments can name either as a goal.
- **Calls to action as A/B tests,** on the existing mechanisms: copy and placement per surface (for example "Race the AI — get pinged when it breaks a record" against "Join N players"), the incentive (record pings, voting on the next music take, early access to new games, a weekly race-the-AI challenge with a role) and the timing (after a win or a record, against on leave). Site and games-site ones are visit experiments with goal `discord_join` (a click on the invite, credited through its code); channel ones are promotion dimensions (`cta` gains a Discord value). Winners ship through the gate like every other experiment.
- **Retention inside Discord:** Discord onboarding questions give roles per favourite game; record and stream pings go by role; a weekly community challenge on one game posts its leaderboard; music-take votes by reaction feed the music A/B plan; the daily recap is improved by its own agent (`recap-ab`) and is not repeated here. The lake measures `active_7d` per join source and per onboarding variant, and the bandit shifts traffic to the sources and calls to action that keep people.
- **Owner-only:** (owner) give the bot Manage Server (to read invites) and turn on the server members and message content intents it needs in the developer portal; (owner) enable Discord Community and Onboarding on the server.
- No dashboards: the learner shifts traffic; the console card only says when a winner ships.

## Acceptance

- Given autonomy is running, when the owner presses Pause, then no Short uploads, no post publishes, no article publishes and no winner ships until Resume, and the card offers Resume.
- Given anyone but the owner presses Pause, then nothing changes.
- Given a Short whose copy and still pass the critic, when it is drafted, then it is approved and scheduled without a card; given the critic holds it, then it is rejected with the critic's reason.
- Given an article draft with a number found in neither the facts nor the history, then the maintainer does not upload it.
- Given an uploaded article that passes the critic and no article went out in the last seven days, then it publishes; a held one is dismissed with the reason.
- Given the lake names a winner whose guardrail is not worse, when the backend sees it, then it is recorded, served to everyone, and one console card says so; when the lake later names the other arm, the backend switches and says so.
- Given an experiment the lake has not planned yet, then the variants endpoints answer without it.
- Given measured Shorts, then their hook styles are weighted by views like the Bluesky dimensions.

## Risks

- **Owner paths stay owner-merged.** A PR that changes CI, deployment, the maintainer itself or the agents' instructions could switch off every other gate; no automated check can judge that safely, so its merge stays the owner's. The plan runner stops at such a step until the owner merges; plan steps should keep these paths out where they can.
- **Pause reaches the plan runner** through `GET /autonomy/switch`; when the backend cannot answer, the runner waits instead of guessing. "pause plans" stays the plan-only pause.
- **Ops self-signing (step 6)** lets a compromised or confused maintainer run approval verbs. Mitigated by the fixed verbs table (retire old containers, vacuum the journal, restart Bugsink or a database), the gate's own limits and the backend's daily cap; `restart-guarded` can still cost minutes of downtime.
- **Critic misses:** an LLM can pass an image that imitates a brand. The deterministic copy checks stay in front, the critic only adds a second look, and Pause stops everything at once.
- **Fewer eyes on content:** no human reads a Short before it goes up. YouTube uploads stay scheduled at a slot (not instantly public), which leaves a short window for Pause.
- **Platform reviews:** Instagram and TikTok publishing depend on Meta's app review and TikTok's audit; either can refuse or take weeks. Until TikTok's audit passes, its posts stay private.
- **Slow tests:** article and itch tests take months at today's traffic; they are bandits or switchbacks, not fixed-horizon tests.

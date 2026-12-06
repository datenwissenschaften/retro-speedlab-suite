# Growth: open items

RetroSpeedLab follows the owner's three phases, always in this order: the MVP, then traffic and optimization (bought traffic included), then A/B tests. The MVP is done (2026-12-05): 24 games, the live search on stream, the website, the docs, Ask me anything and the owner's console. This plan is phase 2: more visitors on www.retrospeedlab.com and more viewers on the stream.

## Decisions (owner, 2026-12-05)

1. **Success is a visit to the website.** Every link the suite publishes carries UTM tags (`utm_source` the channel, `utm_campaign` the topic, `utm_content` the variant), and Umami counts the visits each one brings.
2. **Test everything, follow what works, keep 20 % serendipity.** Which game, which fact, which article, which title, which thumbnail: every channel picks its next post from what brought the most visits, and one in five is a new or random idea.
3. **The maintainer publishes on its own,** without caps or approvals: Bluesky, Discord, YouTube and Shorts, Twitch titles and tags, articles. Each platform's own rules on frequency and self-promotion still hold.
4. **The stream's game is chosen by time block,** by the viewers, new followers and chat each block brings, with the same 20 % serendipity.
5. **Bought traffic: $100 a month.** Which channels is open until researched (step 8); the owner decides and sets up accounts and payment.
6. **The lab no longer improves speedruns;** the times are decent. The search keeps running for the stream.
7. **The owner reads the numbers in Umami,** not in the console.
8. **Phase 3 starts when traffic allows:** once a placement test with a typical effect decides within about two weeks.

## Steps

1. **UTM on every published link:** every link the suite publishes to www.retrospeedlab.com or games.retrospeedlab.com is built with `retrospeedlab.utm.utm_link`, which adds `utm_source`, `utm_campaign` and `utm_content` and refuses a link without one. The promotion desk's Bluesky posts and YouTube descriptions use it when they publish (source the network, campaign the event kind, content the event key), so drafts saved earlier are tagged too. The daily recap's Discord post and Twitch chat line use it too (source `discord` or `twitch`, campaign `recap`, content the variant: form, emoji and sections, such as `bullets-plain-level-run`). An article's links to the two sites, in its Markdown and its LinkedIn text, are tagged with `retrospeedlab.utm.utm_links` when the blog, dev.to and LinkedIn publish it (source `blog`, `devto` or `linkedin`, campaign `article`, content the slug). The Discord heralds use it too (source `discord`, campaign `record`, `release`, `challenge`, `winner` or `badge`, content the event, such as `level:comet_courier` or `comet_courier:2.0.5`). The Twitch chat commands use it too (source `twitch`, campaign `command`, content the command, such as `record` or `vs`). The share pages link back with it too (source `share`, campaign `record` or `highscore`, content the game or `game:run`). The docs site's links carry the tags in its source (source `docs`, campaign `docs`, content the page or `nav`), and a scenario in `tests/backend/features/utm_links.feature` fails on an untagged one. The itch.io pack's menu and the bar over each game link with it too (source `itch`, campaign `pack`, content `menu`, `menu:<game>` or `bar:<game>`). The Twitch panels' texts are built with it too (source `twitch`, campaign `panel`, content the panel) and printed by `uv run python -m retrospeedlab.backend.twitch.panels`. Left: Twitch has no API for panels. Next action: paste the printed panels into the channel's About section (owner).
2. **The owner's Umami dashboard:** Umami answers the daily questions: visitors per day against the week before, visits per UTM source, campaign and content, referrers, game starts per game, and the bought-traffic campaigns. Next action: a re-runnable script in `deploy/umami/` that creates the reports through Umami's API, and a link to them on tools.retrospeedlab.com.
3. **The variant loop:** a lake job reads Umami's visits per `utm_content` and keeps a score per variant and topic; the publishers ask it for their next variant: 80 % by Thompson sampling over the scores (experimentation-toolkit's `thompson_allocation`), 20 % serendipity, a new or random idea that then gets its own score. Next action: the job, its table and the publishers' question.
4. **Twitch discoverability:** each block's title and tags come from the variant loop; the category and schedule stay fixed and public; records become clips automatically. Next action: titles and tags from the loop.
5. **YouTube and Shorts:** records, close finishes and the AI's funniest failures become Shorts and videos automatically, with titles and thumbnails from the variant loop. Next action: find what the suite already uploads and close the gaps.
6. **Website SEO:** a page per game and per record that search engines can index, with titles and descriptions, internal links, the sitemap and fast pages. Next action: measure what Google indexes today and fix the biggest gap.
7. **The stream's game by time block:** the switchback blocks the suite already has choose the next game by what each block brought, with 20 % serendipity. Next action: wire the runner's choice of the stream game to the block results.
8. **Bought traffic, researched:** compare the channels for a retro and speedrun audience (Reddit, Google, YouTube, Twitch, Meta and others) by cost per visit, targeting and minimum spend, and interview the owner in the console with a recommendation. Once he decides and sets up the accounts, run campaigns within $100 a month, tagged like every link, and stop what brings no visits. Next action: the research.
9. **Phase 3 trigger:** every week, compute from Umami how long a placement test with a typical effect would need. Once it is under two weeks, tell the owner in the console and start A/B tests on placements. Next action: the weekly estimate.

10. **Share cards:** after a run, a player gets a card to share ("I beat the AI by 2.3 s on Storm Spire") with the time, the game and a UTM link; every share brings players. Next action: the card and its share button on games.retrospeedlab.com.
11. **Games on itch.io, released on their own:** every game and every new version goes to itch.io with butler, its page links to the live stream and the site with UTM tags. Next action: find what the suite already releases and automate the rest.
12. **Twitch raids and clips:** at the end of each block the stream raids a live channel in retro, speedrun or AI, so they raid back; records become clips on their own. Next action: the raid choice and the Helix calls.
13. **More articles, on their own:** deep dives on what people search for (how an AI speedruns with tree search, PPO on an 8-bit console, building 24 games with Claude), each published to the blog on www, dev.to and LinkedIn, with the canonical on www. Next action: the topic list from search demand and a higher cadence in the article schedule.

Only what runs on its own goes here: no hand posting to communities, no pitches, no manual portal submissions.

## Open

- **Platform rules.** Publishing without caps must not look like spam: each publisher keeps to its platform's limits and rules.
- **Small numbers.** At today's traffic most variants see few visits; scores need a prior and a minimum before they steer.

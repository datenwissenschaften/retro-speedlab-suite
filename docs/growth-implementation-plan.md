# Growth: open items

RetroSpeedLab follows the owner's three phases, always in this order: the MVP, then traffic and optimization (bought traffic included), then A/B tests. The MVP is done (2026-12-05): 24 games, the live search on stream, the website, the docs, Ask me anything and the owner's console. This plan is phase 2: more visitors on www.retrospeedlab.com and more viewers on the stream.

## Decisions (owner, 2026-12-05)

1. **Success is a visit to the website.** Every link the suite publishes carries UTM tags (`utm_source` the channel, `utm_campaign` the topic, `utm_content` the variant), built with `retrospeedlab.utm.utm_link`, and Umami counts the visits each one brings.
2. **Test everything, follow what works, keep 20 % serendipity.** Which game, which fact, which article, which title, which thumbnail: every channel picks its next post from what brought the most visits, and one in five is a new or random idea.
3. **The maintainer publishes on its own,** without caps or approvals: Bluesky, Discord, YouTube and Shorts, Twitch titles and tags, articles. Each platform's own rules on frequency and self-promotion still hold.
4. **The stream's game is chosen by time block,** by the viewers, new followers and chat each block brings, with the same 20 % serendipity.
5. **Bought traffic: $100 a month.** Which channels is open until researched (step 6); the owner decides and sets up accounts and payment.
6. **The lab no longer improves speedruns;** the times are decent. The search keeps running for the stream.
7. **The owner reads the numbers in Umami,** not in the console: tools.retrospeedlab.com links Umami 3's views per website (UTM tags, this week against the last, referrers, game starts per game).
8. **Phase 3 starts when traffic allows:** once a placement test with a typical effect decides within about two weeks.

## Steps

1. **The variant loop:** a lake job reads Umami's visits per `utm_content` and keeps a score per variant and topic; the publishers ask it for their next variant: 80 % by Thompson sampling over the scores (experimentation-toolkit's `thompson_allocation`), 20 % serendipity, a new or random idea that then gets its own score. The hourly Umami snapshot already counts the week's visitors per `utm_source` (`visitors/<source>` in `/tech-stack`) from Umami 3's `metrics?type=utmSource`; `type=utmContent` and `utmCampaign` answer the same way. Next action: the job that keeps visitors per `utm_campaign` and `utm_content` in a table, then the publishers' question.
2. **Twitch discoverability:** each block's title and tags come from the variant loop; the category and schedule stay fixed and public; records become clips automatically. Next action: titles and tags from the loop.
3. **YouTube and Shorts:** records, close finishes and the AI's funniest failures become Shorts and videos automatically, with titles and thumbnails from the variant loop. Next action: find what the suite already uploads and close the gaps.
4. **Website SEO:** a page per game and per record that search engines can index, with titles and descriptions, internal links, the sitemap and fast pages. robots.txt names the sitemap by its full URL and the sitemap lists every public page, including a page per game at `/games/<slug>` with the game's own title, description and canonical URL. The build writes each game page's head, link preview and text into its own HTML, so crawlers and link previews see the game without JavaScript. The hourly Umami snapshot counts the week's visitors from search engines (`search_visitors` in `/tech-stack`) from Umami's referrers. Next action: when search brings visitors, see which pages they land on and give the weak ones better titles and descriptions.
5. **The stream's game by time block:** the switchback blocks the suite already has choose the next game by what each block brought, with 20 % serendipity. The runner asks `/engagement/featured` for each turn's stream game, which weights the turn's games by the lake's `stream_games` ranking and spreads `featured_floor` (0.2) evenly over all of them; the promotion dimensions use the same floor. Next action: once the ranking leaves holdout, compare chat per minute of picked and serendipity turns.
6. **Bought traffic, researched:** compare the channels for a retro and speedrun audience (Reddit, Google, YouTube, Twitch, Meta and others) by cost per visit, targeting and minimum spend, and interview the owner in the console with a recommendation. Once he decides and sets up the accounts, run campaigns within $100 a month, tagged like every link so Umami's UTM view shows them, and stop what brings no visits. Next action: the research.
7. **Phase 3 trigger:** every week, compute from Umami how long a placement test with a typical effect would need. Once it is under two weeks, tell the owner in the console and start A/B tests on placements. The hourly Umami snapshot shows the lower bound in `/tech-stack` (`site_test_weeks`): the weeks of this week's www visits two arms need to reach the lake's `min_exposures` each. Next action: once the running site test reaches its minimum, size it with its measured click rate and the plan's `minimum_effect`.

8. **Share cards:** after a run, a player gets a card to share ("I beat the AI by 2.3 s on Storm Spire") with the time, the game and a UTM link; every share brings players. Next action: the card and its share button on games.retrospeedlab.com.
9. **Games on itch.io, released on their own:** every game and every new version goes to itch.io with butler, its page links to the live stream and the site with UTM tags. The release workflow pushes the HTML5 pack with butler whenever a game version changes; the pack's menu and bars link with `utm_source=itch`. itch.io has no API for the page text, so `retrospeedlab.arcade.itch description` prints it with tagged links and every game's current title. Next action: once the owner has pasted it, watch `visitors/itch` in `/tech-stack`.
10. **Twitch raids and clips:** at the end of each block the stream raids the smallest watched English channel live in its Twitch category, so they raid back; records become clips on their own. Next action: the owner signs Twitch in again with `channel:manage:raids`; then watch whether raids bring raids back.
11. **More articles, on their own:** deep dives on what people search for (how an AI speedruns with tree search, PPO on an 8-bit console, building 24 games with Claude), each published to the blog on www, dev.to and LinkedIn, with the canonical on www. The technical article is drafted Mondays and Thursdays, and the critic passes up to four articles a week. Next action: the topic list from search demand.

Only what runs on its own goes here: no hand posting to communities, no pitches, no manual portal submissions.

## Open

- **itch.io page (owner).** Paste what `uv run python -m retrospeedlab.arcade.itch description` prints into the project's description on itch.io, and again whenever a game's title changes.
- **Twitch panels (owner).** Twitch has no API for panels: paste what `uv run python -m retrospeedlab.backend.twitch.panels` prints into the channel's About section, and again whenever the panel texts change.
- **Platform rules.** Publishing without caps must not look like spam: each publisher keeps to its platform's limits and rules.
- **Small numbers.** At today's traffic most variants see few visits; scores need a prior and a minimum before they steer.

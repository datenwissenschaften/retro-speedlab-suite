# Daily recap: development plan

The daily Discord recap leads with the most interesting thing of the day, never posts a wall of zeros, and learns from the community's reactions which sections, which form and which hour people like. Fully autonomous: no dashboard, no report, no owner click.

## Decisions (owner, 2026-12-02)

1. The recap A/B tests itself on Discord reactions and replies; nobody approves a variant.
2. A model may write the text from the day's facts; hard checks guard it and the fixed template is the fallback.
3. A day with nothing new is skipped.

## Design for later

### Sections

Each section is one fact with its numbers and a link, built only when the day has it (`recap/sections.py`):

| Kind      | Line (example)                                                          | Link             |
| --------- | ----------------------------------------------------------------------- | ---------------- |
| `level`   | Pip Express: Level 2 beaten in 1:30.00                                  | progress page    |
| `best`    | Pip Express: new best, Level 1 in 1:01.00, 1.30 s faster                | progress page    |
| `run`     | Pip Express: the proven run got 3.20 s faster than yesterday            | progress page    |
| `closer`  | Pip Express: Level 4 Upper: 145 frames before the goal (was 160)        | progress page    |
| `lab`     | 2 lab runs on Pip Express, 1 change shipped                             | progress page    |
| `humans`  | 3 new human bests, the latest on Saltskid in 1:52.30                    | the game's page  |
| `rivalry` | Pip Express: the best human run is 1:52.30, 9.80 s behind the AI        | the game's page  |

- At most four sections; the first one leads and links the title.
- Skip rule `nothing_new`: no section, or the same facts as the last recap (a `rivalry` line that did not change), posts nothing.
- The stream chat gets the same facts on one line.

### Text

- The variant's form goes into the prompt: `bullets` (one line per fact) or `story` (one short line), `emoji` or `plain`.
- The Discord bot's model writer (`discord/writer.py`, OpenRouter, the cheap model already set for Discord posts) writes it; its check is per recap: one line per fact or one story line, every number from the facts, no links or hashtags, the brand spelled RetroSpeedLab, no emoji in `plain`. A refused text is retried once, then the template is posted.
- No model configured: the template.

### Measure

- The post's message id, variant, sections, facts and text are kept in `recap_posts`.
- 24 h after posting, the bot reads the message over REST: the reactions (count per emoji), the distinct people who reacted (bots excluded) and the replies (replies to it among the next 100 messages plus its thread's messages). Score = people who reacted + replies.
- A post not readable within 7 days stays unscored and is ignored.

### Learn (`recap/learner.py`)

- Thompson sampling with a Gamma-Poisson posterior per arm: the score of each post is credited to every section kind in it, to its form, its emoji choice and its hour.
- The prior counts as five posts, so the editorial order (`level`, `best`, `humans`, `run`, `lab`, `closer`, `rivalry`) leads until reactions say otherwise; the draws keep exploring.
- Hours: 16, 18 or 20 UTC (18:00, 20:00, 22:00 SAST); at least 12 h after the last recap.
- The learner is pure functions over the stored posts and has no other users, so it can move onto the generic self-approving A/B mechanism once that lands on main.

## Phase 3 steps

Parked until phase 3, the A/B tests (see the growth plan): move these steps back under `## Steps` then.

1. **The learner on the generic A/B mechanism:** the shared experiment chain (`retrospeedlab.experiments.EXPERIMENTS`, the lake's experiment plan, the backend's shipped winners) is on main. Next action: move `recap/learner.py`'s section scores onto it, so a winning recap variant ships and rolls back like every other experiment.
2. (owner) Give the bot's role **Read Message History** in the announcements channel (Server Settings, Channels). No developer-portal change: REST reads need no gateway intent.

## Open

- Ratings and new game versions are not sections yet: ratings carry no time, and releases are already announced on their own.
- Learning is slow at one post a day; check after about 30 posts whether the section scores separate.

## Risks

- Scores are small and noisy; a busy day draws more reactions whatever the variant. Crediting sections rather than whole variants keeps the learning per day useful.
- Reading replies sees only the next 100 messages after the recap.

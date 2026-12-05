# Music A/B tests: open items

Players choose the games' music. Built: M mutes the music in every game; a game under test names its takes (`TAKES`, `load_take`); the games site serves each browser tab one take of the round `music_<slug>_r<n>` and counts its plays as kept, muted and cleared; the lake decides on `kept_rate` and the backend serves the winner to everyone; the maintainer settles a decided round and starts the next one with its music-round skill. Round 1 runs Pip Express's Rooftop Run theme against Express Lane (2.0.5).

## Phase 3 steps

Parked until phase 3, the A/B tests (see the growth plan): move these steps back under `## Steps` then.

1. **Round 1 gathers plays:** the lake planned `music_comet_courier_r1` on the site surface, where only `cta_copy` ran, so the round stayed queued and the games site never served a take; it now plans music rounds on a surface of their own. Next action: after the deploy and the next nightly lake run, check that `gold.experiment_plan` shows the round `running` on the `music` surface, that `/engagement/variants/visits/<id>` serves it, and that views gather in both arms.
2. **A round without a clear winner ends:** today the lake names no winner and the round runs on. Next action: once a round passes the plan's `horizon_weeks` without a winner, the lake ends it and keeps the current take, and the maintainer's music-round skill starts the next round.

## Open


- **Two minutes.** `KEPT_SECONDS` in `arcade/music.js` is a first guess. Once the lake has plays, set it near the median frame count of `campaign-ended`, so kept splits players instead of counting almost all or almost none.
- **Paused time counts.** The kept clock runs while the tab is visible, also while the game is paused with P. Count frames instead if pausing turns out common.
- **Votes count per play, not per visitor**, like `win_dialog`; a visitor with many plays weighs more.
- **Pace.** One game at a time until the first round shows how long a round takes.

# Music A/B tests: open items

Players choose the games' music. Built: M mutes the music in every game; a game under test names its takes (`TAKES`, `load_take`); the games site serves each browser tab one take of the round `music_<slug>_r<n>` and counts its plays as kept, muted and cleared; the lake decides on `kept_rate` and the backend serves the winner to everyone; the maintainer settles a decided round and starts the next one with its music-round skill. Round 1 runs Pip Express's Rooftop Run theme against Express Lane (2.0.5).

## Steps

1. **Round 1 is live:** the cutover deployed the tests on www.retrospeedlab.com and games.retrospeedlab.com. Next action: check that `music_comet_courier_r1` appears in `gold.experiment_plan` and gathers views in both arms; if it does not, find and fix why.
2. **A round without a clear winner ends:** today the lake names no winner and the round runs on. Next action: once a round passes the plan's `horizon_weeks` without a winner, the lake ends it and keeps the current take, and the maintainer's music-round skill starts the next round.

## Open


- **Two minutes.** `KEPT_SECONDS` in `arcade/music.js` is a first guess. Once the lake has plays, set it near the median frame count of `campaign-ended`, so kept splits players instead of counting almost all or almost none.
- **Paused time counts.** The kept clock runs while the tab is visible, also while the game is paused with P. Count frames instead if pausing turns out common.
- **Votes count per play, not per visitor**, like `win_dialog`; a visitor with many plays weighs more.
- **Pace.** One game at a time until the first round shows how long a round takes.

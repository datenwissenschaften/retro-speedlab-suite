# Music A/B tests: open items

Players choose the games' music. Built: M mutes the music in every game; a game under test names its takes (`TAKES`, `load_take`); the games site serves each browser tab one take of the round `music_<slug>_r<n>` and counts its plays as kept, muted and cleared; the lake decides on `kept_rate` and the backend serves the winner to everyone; the maintainer settles a decided round and starts the next one with its music-round skill. Round 1 runs Pip Express's Rooftop Run theme against Express Lane (2.0.5).

## Open

- **Deploy.** The tests run on www.retrospeedlab.com and games.retrospeedlab.com after the cutover; until then nothing is deployed (owner, 2026-12-01). Next action, after the cutover: check that `music_comet_courier_r1` gathers views in the experiment plan.
- **Two minutes.** `KEPT_SECONDS` in `arcade/music.js` is a first guess. Once the lake has plays, set it near the median frame count of `campaign-ended`, so kept splits players instead of counting almost all or almost none.
- **Paused time counts.** The kept clock runs while the tab is visible, also while the game is paused with P. Count frames instead if pausing turns out common.
- **Votes count per play, not per visitor**, like `win_dialog`; a visitor with many plays weighs more.
- **A round without a clear winner never decides.** The lake names no winner and the round runs on. Next action: the stopping rule of the autonomy plan, keeping the current take once a round passes its horizon.
- **Pace.** One game at a time until the first round shows how long a round takes.
- **Ratings.** `playingTake()` in `arcade/music.js` returns `{ round, take }` or `null`: the take a rating carries (game-ratings plan).
- **A new round before the nightly plan.** `planned()` in `backend/engagement/variants.py` fails while `gold.experiment_plan` lacks an experiment and no plan was read since the backend started, so after a deploy that adds a round every site experiment shows its control until the nightly engagement job. Next action: serve an unplanned experiment as queued (autonomy plan), before rounds ship on their own.

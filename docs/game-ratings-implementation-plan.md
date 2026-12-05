# Game ratings: development plan

Players rate a game when a run ends or when they are about to leave: five categories, one to five stars. The ratings show the maintainer each game's weakest side, and it improves that side on its own, one patch at a time, and checks with the next version's ratings whether the change helped.

Built: the card on the games site (`arcade/rating.js`, `rating.html`), the API and table (`backend/ratings/`, lake topic `games.ratings`), and the maintainer's tasks (the Ratings section of `deploy/maintainer/brief.md`). The privacy page and the games site's notes name what a rating keeps.

## Decisions (owner, 2026-12-01)

1. The page asks after a run ends (a win, a campaign run that ends without a win, a restart with R) and on leave intent, at most once per game and visit. Browsers allow no page dialog while a tab closes, so leaving is caught before that: the mouse heading out of the top of the window.
2. Five categories, one to five stars each: Gameplay, Graphics, Sound, Controls, Fun. No free text.
3. Anyone can rate, without sign-in: one rating per game, version and visit, rate-limited per IP. A signed-in player's rating carries their player id.
4. The maintainer ships the improvements on its own when the checks pass and every old run still replays.

## Phase 3 steps

Parked until phase 3, the A/B tests (see the growth plan): move these steps back under `## Steps` then.

1. **Sound per take:** the card already sends the take that played (`playedTake()` in `arcade/rating.js` reads `playingTake()` from `arcade/music.js`) and the table keeps it. Next action: a Gherkin scenario in `tests/backend/ratings` with Sound ratings for two takes of one game, then let `GET /games/{slug}/ratings` return the Sound mean per take.

## Open


- Thresholds are first guesses, named in the Ratings section of `deploy/maintainer/brief.md`: at least 30 ratings, half a star below the collection, and a quarter star worse before a restore. Set them once the first weeks show how many ratings a game gets; the rate limit `RATINGS` (30 an hour per address) in `backend/ratings/router.py` too.
- Saved highscores before shipping: the suite's checks replay every route and movie, but the saved human highscores live only in the database, so the maintainer sees a broken one only after the deploy, in `/lakehouse/verification`, and restores the change in its next run. Replaying them before an improvement ships belongs in the self-approval gate of the autonomy plan.
- The card shows only when the window has room beside the game (the same media query as the controls panel); a narrow window is never asked. Check in the first weeks whether that loses many ratings.

---
name: lab24-game
description: Design, build or change a RetroSpeedLab24 game in this repository - the cartridge with its campaign and endless mode, its speedrun wrapper, its route and its entry in collection.yaml. Use for a new game, a new version of a game, its controls, its art and music, its endless mode, or what viewers see of its memory on the stream.
---

# Building a RetroSpeedLab24 game

RetroSpeedLab24 is a collection of original 8-bit games that an AI writes and RetroSpeedLab's TAS search speedruns live on Twitch. Every game is a cartridge for the engine in `src/retrospeedlab/engine/`. Read `docs-site/pages/code/engine.md` (the cartridge contract), `docs-site/pages/code/games.md`, `AGENTS.md` (the code style) and two finished games (`src/retrospeedlab/games/comet_courier/`, `src/retrospeedlab/games/sumspire/`) before you start.

## The bar

- RetroSpeedLab24 holds 24 games in total. Number a new game after the last one in `src/retrospeedlab/games/collection.yaml`, and never build a 25th.
- Original: never a recreation. Genres and mechanics are free; names, characters, art, music, sounds, levels and UI of existing games are not. Invent the world, the hero and the name.
- One twist that makes the genre fresh, stated in one line in the pitch.
- Polished and fun to watch: readable at a glance, strong feedback (sparks, numbers, banners, screen shake used sparingly), its own chiptune per stage, distinct sound effects, clean pixel art in the 16-colour palette at 256x240.
- A skilled run takes about 5 minutes over about 6 stages and ends with a boss or a climax: the verified `full.route` lands between 4:30 and 5:30, reached with real content, never with waits or padding.
- Speedrunnable: there is real skill in finishing faster (routing, risk, movement tech), and the run is fully deterministic. All state lives in RAM (`RAM_SIZE = 2048`, `bytes(ram)` is a savestate); randomness is seeded and stored in RAM.
- Two modes: the campaign (the hand-built stages above, the one the AI speedruns) and an endless mode of levels generated on the fly, unlocked by winning the campaign once.
- Ships with `VERSION`, `CHANGELOG.md` and a `SPRITES` dict.

## Controls

- A is the main action, B the secondary one; the same action uses the same button in every game.
- START starts the campaign, and on the win screen, after the timer, returns to the title.
- SELECT on the title starts endless mode once it is unlocked, and does nothing before; START and A never start endless.
- Movement feels responsive and forgiving where it helps: input buffering, coyote time, aim assist where it fits.
- On-screen hints name the real keys (`ARROWS`, `X`, `Z`, `ENTER`) and fit on the screen with a margin.
- `src/retrospeedlab/games/collection.yaml` lists what each button does in this game under `controls` (`PAD`, `A`, `B`, `SELECT`, `START`); games.retrospeedlab.com shows it.
- Keyboard players use the engine's key map (`retrospeedlab.engine/player.py`): arrows or WASD, A on X/Space/K, B on Z/Y/J, START on Enter, SELECT on Shift/C/L, P pauses, M turns the music off and on, R powers on again and restarts the clock. Gamepads work through the same buttons, and so do touch screens: the page shows Pyxel's virtual gamepad (`gamepad="enabled"`), whose lower face button is A, the right and left ones B, with SELECT and START below.
- M mutes channels 0 to 2 only, so the music plays on channels 0 to 2 and every sound effect on channel 3 (`EFFECT_CHANNEL = 3`).
- Players choose the music: a theme under an A/B round keeps every take in `TAKES` with `load_take(take)`, each with three voices of equal length (`tests/games/test_takes.py`).

## Endless mode

Every game ships with the campaign and an endless mode, and both follow these rules:

- `reset(ram, unlocked)` powers on. `unlocked` is true when this player has won the campaign before: the browser keeps it in localStorage and the desktop player in `~/.lab24/unlocked.json`. The TAS search, the runner and the highscore verifier always pass `False`.
- One RAM byte holds the unlock. `reset` sets it, every path that clears RAM keeps it, and leaving the win screen sets it (never on the won frame itself), so a fresh winner sees endless offered on the title.
- Locked, the game plays exactly as a campaign-only game: endless code and endless RAM are never touched, and SELECT on the title changes nothing. Unlocked, a campaign started with START or A plays the same frames as locked; only the unlock byte differs. A test replays `full.route` both ways and compares every frame.
- The title says `LOCKED_HINT` or `UNLOCKED_HINT` from `src/retrospeedlab/games/shared/endless.py`; `ENDLESS_BUTTON` (SELECT) starts an endless run when unlocked.
- Endless levels are generated on the fly, without end, from a run seed taken from RAM the moment SELECT is pressed, with the PRNG state in RAM (`src/retrospeedlab/games/shared/lcg.py`, `level_seed(seed, n)`): never Python `random`, time, `hash()` or `id()`. Level n is a pure function of the seed and n, so the same seed and inputs always give the same run.
- Levels are built from the game's own building blocks (its chunks, rooms, waves and tiles) with its own mechanics, art, palette and music, and never imitate an existing commercial game.
- Difficulty ramps with n up to a cap, and every generated level stays fair. A test generates hundreds of levels over several seeds, past the cap, and checks a solvability criterion that fits the game, ideally through the real `step()`.
- The HUD shows ENDLESS with the levels cleared (and the score where the game keeps one). The run ends at the game's own failure on an endless game-over screen with the levels cleared, and START returns to the title, still unlocked.
- `endless(ram)` is true from the frame an endless run starts until it is back on the title; there `won(ram)` stays False and `level(ram)` counts the levels cleared. The site keeps each player's endless best in localStorage and shows it on the game page.

## The speedrun wrapper

- `src/retrospeedlab/games/speedrun/<slug>.py` has a `Wrapper` with states for the menu, every stage and the ending, each with a `goal` that reads naturally on the stream ("Clear Rooftop Run", "Defeat the Hoard King").
- One action table for the whole game, including a START action. Core supports only one table per game.
- The RAM reader exposes what the search needs: mode, stage, timer, won or lost, lives and health, the game's own resource and a progress measure that grows as the run gets closer to the goal.
- What viewers see of the memory on the stream is chosen on purpose: only the values that tell the story (stage, lives, health, the game's resource, position), each with a readable label, and an index shown counted from 1 so it matches the game's own screen. Internal values like a mode code stay hidden.
- `src/retrospeedlab/games/speedrun/runs/<slug>/full.route` is a scripted run that beats the game, and a test replays it from power-on.

## The global highscore

Humans race the AI on one public board per minor version (`major.minor`): every patch of it shares the board, and each run keeps the exact version it was replayed on. The browser records every input from power-on; when the human wins, the page offers "Save to the highscore with Discord", and the server replays those inputs headless and takes the time from the replay. Every game follows these rules so that works:

- `cartridge.py` exposes `level(ram)`, the level being played counted from 0 that grows by one as each level is cleared, and `won(ram)`, true from the frame the run is won (the boss falls or the finale starts). Both read the same RAM as the wrapper's `level()` and `finished()`: `codes.py` names `WON`, and `finished()` returns `self.mode in WON`, so a human's splits and time land on the same frames as the AI's.
- Nothing about a run lives outside RAM, and power-on is the same every time, so recorded inputs replay frame for frame on the server.
- `hero(ram)`, `camera(ram)` and `dead(ram)` say where the hero's sprite centre is in the world (`(area, x, y)`, `None` off the play field), which world position the screen's top-left shows, and when the hero goes down or the run is lost. The page draws the ghost of the fastest verified run and other players' deaths from them, so check with stills that the hero sits on `hero - camera`.
- RAM byte 0 is the mode and mode 0 is the title, held until START (or SELECT, unlocked) leaves it: the site counts a human play started on the frame the run leaves the title and reports `level(ram)` where a campaign run returns to the title or the tab closes without a win, and `tests/games/test_title.py` checks every game.
- The win screen shows the final time and stays up until START; the page puts its save dialog over the bottom of the screen, so keep the time and the hero's victory clear of the bottom quarter.
- The board belongs to the minor version in `src/retrospeedlab/games/collection.yaml`, and the server only accepts runs of the version games.retrospeedlab.com serves. After a version bump, the autodeploy deploys the site and the backend once CI passed on `main`, so players can save times again.

## Story and cutscenes

Players care about a run when they care about the hero. Every game gives its hero a reason to run, shows it in an intro cutscene and pays it off in an outro. The heroes, their motives and their shots are in `docs/story-implementation-plan.md`.

- One world: every hero lodges in my lab, an old steam works by the harbour with 24 rooms; room N is game N. I only narrate: I never built, coach or rival the heroes inside the story.
- Warm and plucky, light humour, never grim. Moving is welcome: the story may make a player swallow hard, then smile. Original names and places only.
- `collection.yaml` names the `hero` and holds `story` (how they ended up in my lab) and `hook` (my narrator line), each at most 90 characters; the sites, itch and the stream read them from there.
- The hero bible, written before the cutscenes: who they are in the lab, why they are here, what they want, an everyday feeling the motive rests on (late, a promise, locked out, a noise all night, a gift for someone), one cherished object, one quirk shown by animation, and the payoff. The motive uses the game's own verb (a courier delivers, a climber climbs), and the score never rewards the opposite of the motive.
- Show, don't tell: one planned feeling beat per stage made by events and props, not text; the stages rise to a low point at stage 4 or 5, a climax at the boss and a warm payoff. The hero's motif from the title theme comes back, changed, in the outro.
- Emotion: the hero acts for someone who would be hurt if they failed; the intro states a promise or stake early; the outro has a quiet moment of longing or loneliness (sparse or silent music) before the payoff; the payoff shows the other person's joy and a small gesture back; the hero's motif appears as an object or a sound inside the story (Pip's title motif plays from Mrs Odd's music box).
- Stated times fit the run: a five-minute game never says "two minutes", and every clock on screen agrees with the captions.
- The boss stands between the hero and the goal: the intro shows why the hero must get past it, and the outro shows the goal reached because it is beaten.
- Going down is kind and quick: at most 30 frames before control returns, never a scolding.
- Cutscenes use `src/retrospeedlab/games/shared/cutscene.py` and the lab drawers in `src/retrospeedlab/games/shared/lab.py`; the game's shots live in `games/<slug>/story.py` as data.
- Intro: mode `STORY`, entered by START or A from the title (SELECT for endless skips it), at most 1500 frames in at most 8 shots, shot 1 in the hero's lab room. A fresh START or A press ends it at once, and `START: SKIP` shows in the band.
- Outro: mode `OUTRO`, from the won frame (`OUTRO` is in `WON`), at most 1080 frames in at most 6 shots, the last on the lab front with the hero's window lit. Captions sit at the top and nothing important in the bottom quarter, where the save dialog opens. A fresh press jumps to the time panel.
- Captions: at most 2 lines of at most 38 glyphs of the shared font, typed one glyph per frame, readable for at least 90 more frames; a shot lasts at most 255 frames (one RAM byte clock). Shots are real animation: sprites move, the scene changes, a sound cue opens each shot.
- Deterministic: `step` reads only RAM and the pressed buttons; the shot index is one RAM byte and the mode timer is the shot clock; positions and typed text are computed from the clock in `draw`.
- `tests/games/test_cutscenes.py` checks every game: a skip on the first `STORY` frame reaches stage 1 within 2 frames, an unskipped intro lasts exactly its frames, every caption fits, and `OUTRO` is in `WON`.
- Adding an intro shifts every input after START, so it is a major version with a new `full.route` and a fresh board; an outro alone is a patch.

## Done means

- `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright` and `uv run pytest -q` pass (run them in WSL).
- A full-run video with sound and stills are rendered with `tools.preview` into `renders/<slug>/` (the title locked and unlocked, early and ramped endless levels and the endless game over included), and you have looked at the stills and fixed anything ugly or unreadable.
- `src/retrospeedlab/games/collection.yaml` lists the game; its entry sets `released` to the day it ships (ISO `YYYY-MM-DD`, unquoted), and the sites show it as NEW for 14 days. A version bump never changes `released`.
- `tests/games/<slug>/test_<slug>_endless.py` covers the unlock, the locked and unlocked campaign replays, endless determinism, the solvability of generated levels and endless progress.
- Every change to a game's cartridge bumps its version in `cartridge.py` and `src/retrospeedlab/games/collection.yaml`, with a `CHANGELOG.md` entry that opens with one sentence of at most 90 characters saying what changed for players: patch when gameplay is unchanged and every old run replays, minor for new features or modes, major when old runs no longer replay.

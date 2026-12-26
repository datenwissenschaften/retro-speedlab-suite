# Changelog

## 4.0.1

- The keep now lights once, when Fen sees it from his window.
- The outro opens on the moth flying off while Nell climbs to the dark lamp.
- Gameplay is unchanged and START or A still skips at once, so every 4.0.0 run replays frame for frame.

## 4.0.0

- Nell has a story now: she lights the keep so her little brother Fen can sleep.
- The intro opens in Room 2 of my lab: Nell hums Fen the lamp song and promises him no dark, then the Gloam Moth drinks the keep's light. The outro lights it again, Fen hums back and flashes his torch, and the last shot is the lab front with her window lit, to a fanfare on her theme.
- START or A skips the intro at once, and a fresh START or A in the outro jumps straight to your time.
- The clock starts with the intro, so every input after START moves: 3.x runs no longer replay, and a fresh board opens.

## 3.0.3

- Ghost runs and death markers now show on games.retrospeedlab.com.
- The cartridge tells the player where Nell is, where the screen looks and when Nell goes down, for ghost runs and death markers on games.retrospeedlab.com. Gameplay is unchanged, so every 3.0.2 run replays frame for frame.

## 3.0.2

- The title screen names the collection RetroSpeedLab24.

## 3.0.1

- The LAB24 title screen: the logo, one line about the game, Nell and her wisp, PRESS START, and an ENDLESS badge once endless is unlocked. The control list and the lock notice are gone.
- Lamplit Hall teaches throw, blink, aim and recall on cards that show once, where they matter, then go.
- New area lines and a closing line on the win screen.
- Gameplay is unchanged, so every 3.0.0 run replays frame for frame.

## 3.0.0

- A blink takes a moment: Nell reforms in her shield glow before she can walk again, and the wisp needs its cooldown before the next throw. Chaining short throws and blinks no longer keeps her shielded or carries her faster than walking; a long blink across a pit or a room still beats walking.
- The full route takes about five seconds longer, 5:01.
- Old routes no longer replay, so the highscore board starts fresh.

## 2.0.0

- A five-minute run: six new rooms close four areas. Lamplit Hall stays as it was, so a new player warms up first.
- Mirror Gallery ends in the Looking Glass: four braziers sealed in mirror pockets on both sides of a chasm, lit by bouncing the wisp off the far mirrors, then a blink across.
- Moth Garden ends in the Moonlit Pond, five moths over a pool with a brazier on its island, and the Willow Bower, eight moths, four corner braziers and two on an island ringed by a moat.
- Timber Forge climbs on into the Flue: blink up over a pit band, then light a brazier so its fire wisp flies back past Nell and burns a door into a sealed pocket.
- Clockwork Spire climbs on into the Escapement, where one mirror sends the wisp to either brazier and a crystal behind a grate flips it, and the Mainspring, where a fire wisp turned by a mirror burns through two timber walls across a chasm and the last two braziers need the mirrors flipped between them.
- Throwing, blinking and recalling the wisp work exactly as before. Endless mode is unchanged.
- Old routes no longer replay, so the highscore board starts fresh.

## 1.2.1

- The screen edge is a plain wall for the wisp: a wisp flying off the bottom or right edge of a room with an open border no longer crashes the game, and one at the left or top edge no longer reads a tile from the other side of the room (which could light a brazier or flip a crystal there).
- Gameplay is otherwise unchanged, so every 1.2.0 run replays frame for frame.

## 1.2.0

- Endless mode: an endless run of single-room levels built on the fly from the run's seed. Each level packs three chunks between the entry and the gate, made of the campaign's own pieces: pit bands to blink across, grate walls the wisp flies through, a timber wall to burn with a fire wisp from its brazier, mirror nooks that hide a brazier, wall braziers and moths. The same seed and inputs always build the same levels.
- The ramp: one barrier at first, two from level 5 and three from level 9; mirror nooks and moths from level 2, timber walls from level 3, brazier islands in the pits from level 4, wide pits from level 7; more wall braziers and up to six moths, capped from level 13 on. Every generated level is beatable with Nell's real moves.
- The HUD shows ENDLESS with the levels cleared, the time, the score and the lives left. Each level's intro names its braziers and moths; a run has three lives (a fall or a knockout costs one), and losing the last ends it on a THE WISP GOES DARK screen with the levels cleared, score, best chain and time, and ENTER returns to the title.
- Unlock it by winning the campaign once: the browser remembers it, the desktop player keeps it in `~/.lab24/unlocked.json`. Then Shift (SELECT) on the title starts an endless run; the title shows how to unlock or start it.
- The campaign is unchanged, so every 1.1.1 run replays frame for frame.

## 1.1.1

- The collection is now LAB24, 24 games in total: the title screen says LAB24 #2.
- Gameplay is unchanged, so every 1.1.0 run replays frame for frame.

## 1.1.0

- X starts the game from the title as well as ENTER, and the title says PRESS X OR ENTER.
- The win screen waits two seconds before PRESS ENTER returns to the title, so the final time is never skipped by accident.
- The title's control line keeps a margin to the screen edges.
- The win screen shows the Gloam Moth's split instead of 0:00.00, and its PRESS ENTER is bright enough to read.
- The speedrun states read naturally on the stream: "Clear Lamplit Hall" to "Clear Clockwork Spire", then "Defeat the Gloam Moth".
- Gameplay is unchanged, so every 1.0.0 run replays frame for frame.
- The stream shows viewers only the memory that tells the story, with readable labels: Area and Room (counted from 1, as on the HUD), health and Nell's position; internal codes like the mode stay hidden.

## 1.0.0

- First release of LAB50 #2, Blinkwisp: a top-down action-puzzle game about throwing a wisp of light and blinking to wherever it is.
- Five areas of five to six flip-screen rooms each (Lamplit Hall, Mirror Gallery, Moth Garden, Timber Forge, Clockwork Spire) and the Gloam Moth boss.
- Mechanics: throw, blink, recall, braziers, gates, pits, grates, mirrors, moths, fire wisp and timber, crystals that flip every mirror.
- Shortcuts: a grate window over the stepping stones skips Iron Bars, a grate window in the Bank Gallery skips the Mirror Stair.
- Chain counter, per-area split timer, wisp trail, landing marker, blink streak, particles, screen shake, music for every area and the boss.

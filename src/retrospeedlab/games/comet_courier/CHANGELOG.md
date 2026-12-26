# Pip Express changelog

## 3.0.2

- Pip's story adds up now: five minutes to keep her promise, and Ironmaw in the way.
- A new intro shot shows Mrs Odd's house behind the Forge Works: the only way there runs through it.
- Ironmaw's fiery tongue snatches letters from the post chute. The promise is a sepia flashback.
- Every clock agrees: the alarm says 6:55, the tower 6:57, and the knock comes at 7:00, before she pours her tea.
- START or A still skips at once, so every 3.0.1 run replays frame for frame.

## 3.0.1

- Pip's story is longer and more moving: a promise to Mrs Odd, kept at 7:00 sharp.
- The intro shows why: her grandson could not come home, so Pip promised to bring his parcel to her door before tea.
- The outro waits with Mrs Odd at her table, then the parcel opens into a music box that plays Pip's theme.
- Captions type faster. START or A still skips at once, so every 3.0.0 run that skips replays frame for frame.

## 3.0.0

- Pip has a story now: an intro shows why she runs, and an outro shows the parcel arrive.
- The intro opens in Room 1 of my lab: Pip overslept, the birthday parcel goes at 7:00, and something in the forge eats the post. The outro delivers it and ends on the lab front with her window lit, to a fanfare on her theme.
- START or A skips the intro at once, and a fresh START or A in the outro jumps straight to your time.
- The clock starts with the intro, so every input after START moves: 2.x runs no longer replay, and a fresh board opens.

## 2.0.5

- A new music take, Express Lane, is in the A/B test. It is a power-pop take on the Rooftop Run theme, and the take players keep the music on for becomes the theme. Gameplay is unchanged, so every 2.0.4 run replays frame for frame.

## 2.0.4

- The cartridge tells the player where Pip is, where the screen looks and when Pip goes down, for ghost runs and death markers on games.retrospeedlab.com. Gameplay is unchanged, so every 2.0.3 run replays frame for frame.

## 2.0.3

- The game is now called Pip Express, on the title screen and everywhere it is listed.

## 2.0.2

- The title screen names the collection RetroSpeedLab24.

## 2.0.1

- The LAB24 title screen: the logo, one line about the game, Pip running, PRESS START, and an ENDLESS badge once endless is unlocked. The control list, the lock notice and the footer are gone.
- Rooftop Run teaches jump and dash on cards that show once, where they matter, then go.
- The HUD and the speedrun splits name the stage (Rooftop Run, Noodle Row, …) instead of STAGE 1 to 5; Neon Alley is now Noodle Row, and the boss stage is The Furnace.
- New stage lines and a new ending, shown on a solid panel.
- Gameplay is unchanged, so every 2.0.0 run replays frame for frame.

## 2.0.0

- A five-minute run: past its halfway checkpoint every road stage runs on through a second leg built from the whole chunks of its own and the earlier stages, the busiest ones last, before the mailbox, so every road stage is a little over twice as long.
- The checkpoint moves to where the second leg starts, so a lost life never sends Pip back through the first half again.
- Ironmaw takes 16 hits instead of 10 and turns furious at 8.
- More room per stage: up to 96 foes and 192 star shards and rocks.
- Old routes no longer replay, so the highscore board starts fresh.

## 1.2.0

- Endless mode: an endless run of deliveries after the campaign. Every level is built on the fly from the run's seed: a start pad, then whole chunks of the five campaign stages (cut wherever both sides stand on flat ground, set pieces like the Sky Cables climbs left out) recombined in a new order, a checkpoint halfway and a mailbox at the end, painted in one of the five stage themes with that stage's music.
- The ramp: levels grow from 3 to 7 chunks, the pool moves from Rooftop Run chunks to Forge Works, Sky Cables and Storm Spire chunks, and up to half the star shards are left out; the ramp caps at the ninth level, and every chunk is crossable from a standstill without a hit.
- The HUD shows ENDLESS with the levels cleared next to the score; the run ends at the usual game over with an endless game-over screen of the levels cleared, the score and the time, and ENTER returns to the title.
- Unlock it by winning the campaign once: the browser remembers it, the desktop player keeps it in `~/.lab24/unlocked.json`. Then Shift (SELECT) on the title starts an endless run; the title says WIN ONCE TO UNLOCK ENDLESS until then.
- The campaign is unchanged, so every 1.1.1 run replays frame for frame.

## 1.1.1

- The collection is now LAB24, 24 games in total: the title screen says LAB24 #1.
- Gameplay is unchanged, so every 1.1.0 run replays frame for frame.

## 1.1.0

- X starts the game from the title as well as ENTER, and the title says PRESS X OR ENTER.
- The win screen no longer ends the cartridge: after two seconds it says PRESS ENTER, and ENTER returns to the title.
- The speedrun states read naturally on the stream: "Clear Rooftop Run" to "Clear Storm Spire", then "Defeat Ironmaw".
- Gameplay is unchanged, so every 1.0.0 run replays frame for frame.
- The stream shows viewers only the memory that tells the story, with readable labels: Stage (counted from 1), lives, health, heat and Pip's position; internal codes like the mode stay hidden.

## 1.0.0

- First release as LAB50 #1.
- Core idea: momentum is power. Pip's comet tail heats up while she moves faster than a run; at BLAZE she smashes through enemies, sparks and cracked comet rock.
- Five stages (Rooftop Run, Neon Alley, Forge Works, Sky Cables, Storm Spire) and the Ironmaw boss, each stage with a checkpoint, a split timer and a BLAZE shortcut.
- Run, variable jump with coyote time and jump buffering, air dash, comet jump, bunny hop, wall kick, springs, comet orbs, stomp combos and damage boosts. Every kill feeds momentum (speed boost, dash refresh, heat), so fast routes plough through enemies and combos climb.
- Ironmaw has 10 HP, charges into walls to get stunned, then volleys sparks or hops with shockwaves; stomps and BLAZE hits hurt it, more while stunned.
- One chiptune per stage plus title, boss and ending themes; sound effects driven by RAM event flags.
- Speedrun timer counts frames from START to Ironmaw's defeat.

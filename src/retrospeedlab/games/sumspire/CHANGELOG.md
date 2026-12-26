# Sumspire changelog

## 3.0.1

- The intro shows what the thief left behind: bare shelves and a trail of crumbs.
- Only a caption changed. START or A still skips at once, so every 3.0.0 run replays frame for frame.

## 3.0.0

- Glub has a story now: she climbs to win back Crumb's winter seeds, and not eat one.
- The intro opens in Room 5 of my lab, the pantry: Crumb the mouse saved seeds all autumn, rang her thimble bell for supper, and woke to bare shelves. The Hoard King took it all.
- The outro brings the hoard home: Crumb waits by one candle, the door creaks, the shelves fill, and her bell rings Glub's theme. It ends on the lab front with window 5 lit.
- START or A skips the intro at once, and a fresh START or A in the outro jumps straight to your time. SELECT for endless skips the story.
- The clock starts with the intro, so every input after START moves: 2.x runs no longer replay, and a fresh board opens.

## 2.0.4

- Ghost runs and death markers now show on games.retrospeedlab.com.
- The cartridge tells the player where Glub is, where the screen looks and when Glub goes down, for ghost runs and death markers on games.retrospeedlab.com. Gameplay is unchanged, so every 2.0.3 run replays frame for frame.

## 2.0.3

- Big numbers read short over foes, the Hoard King and the gains: 24.7K, 428K, 8.0M. Lime still means swallow, red still means run.
- The power counter and the win screen say MAX at the power cap instead of 9999999.
- Every tower has its own set piece behind its rooms, moving from room to room: a mossy guardian under hanging vines, strings of paper lanterns and a bell, a frosted round window under icicles, turning gears and a pendulum, a glowing hearth with rising embers, and crown banners over a pile of gold.
- Gameplay is unchanged, so every 2.0.2 run replays frame for frame.

## 2.0.2

- The title screen names the collection RetroSpeedLab24.

## 2.0.1

- The LAB24 title screen: the logo, one line about the game, Glub eating her way up the spire, PRESS START, and an ENDLESS badge once endless is unlocked. The control list, the lock notice and the footer are gone.
- Moss Steps teaches swallowing, jump, lunge and weight on cards that show once, on the floors where they matter, then go.
- New tower lines and a new closing line on the win screen.
- Gameplay is unchanged, so every 2.0.0 run replays frame for frame.

## 2.0.0

- A five-minute climb: every tower now opens with new lower floors before its old ones, four in each and five in Moss Steps and Lantern Loft, 60 floors and the throne in all. Glub starts each tower tiny again, at power 2 to 80, and the lower floors teach and then test the tower's own trick: Moss Steps serves her first meals, Lantern Loft makes her slip up one-tile shafts, Frost Flue drops her down shafts past hoppers, Gear Gallery locks meals until the right one goes first, Ember Chimney lines every ledge with spikes, and Crown Summit mixes springs, hoppers, walkers and fliers.
- Every lower floor has a warden bigger than Glub, so she swallows just enough to outgrow it; the later ones guard the way with fliers and walkers far too big to swallow.
- The old floors keep their layouts and puzzles; in the first four towers their numbers grow to match the power Glub now brings to them.
- Old routes no longer replay, so the highscore board starts fresh.

## 1.2.0

- Endless mode: an endless climb of generated floors, one after another, until the last life is gone. Each floor is built on the fly from the run's seed (taken from the title's random word the moment SHIFT is pressed) and the floor's number, so the same inputs always give the same run. Two kinds alternate: climb floors, where Glub climbs one-way ledges past spikes to a summit warden beside the door, and every third floor a crash floor, where she swallows a row of meals to grow heavy and smashes down through three crumbling floors to the warden at the bottom. Meals are the tower's own sitters, walkers, hoppers and fliers, each numbered so it can be swallowed in order, with every floor in a tower's palette and music.
- The climb gets harder up to floor 17: more meals per floor, locked meals that are bigger than Glub when she reaches their ledge, so another meal there has to go first, walkers, then hoppers, then fliers, more and wider spike pits, bigger numbers, and no spare meals for the warden.
- The HUD shows ENDLESS and the floors cleared next to Glub's power and the clock; the endless game over screen shows the floors cleared, the meals swallowed, the best chain, the close calls and the time, and ENTER returns to the title.
- Win the campaign once to unlock it: the browser remembers the win, the desktop player keeps it in `~/.lab24/unlocked.json`. Then SHIFT (SELECT) on the title starts endless mode; until then the title says WIN ONCE TO UNLOCK ENDLESS.
- The campaign is unchanged, so every 1.1.1 run replays frame for frame.

## 1.1.1

- The collection is now LAB24, 24 games in total: the title screen says LAB24 #5.
- Gameplay is unchanged, so every 1.1.0 run replays frame for frame.

## 1.1.0

- X starts the game from the title as well as ENTER, and the title says PRESS X OR ENTER.
- The win screen no longer ends the cartridge: after two seconds it says PRESS ENTER, and ENTER returns to the title.
- The title's PRESS prompt sits under the logo instead of under the climbing Glub.
- The speedrun states read naturally on the stream: "Clear Moss Steps" to "Clear Ember Chimney", then "Defeat the Hoard King".
- Gameplay is unchanged, so every 1.0.0 run replays frame for frame.
- The stream shows viewers only the memory that tells the story, with readable labels: Tower, Floor and Size (counted from 1, as on the HUD), lives, health, power and Glub's position; internal codes like the mode stay hidden.

## 1.0.0

- First release as LAB50 #5.
- Core idea: power is size. Glub swallows any foe whose number is smaller than hers and adds it to her own; touching a bigger number hurts, an equal one bounces her off. Every bite also makes her bigger: small Glub jumps four tiles high and slips through one-tile gaps, medium Glub jumps three, large Glub only two but crashes through crumbling floors.
- Six towers, 34 floors and a throne: Moss Steps, Lantern Loft, Frost Flue, Gear Gallery and Ember Chimney have six floors each, Crown Summit four before the throne. Each floor's door stays locked until its numbered warden is swallowed; power resets to each tower's start value.
- The first five towers close with two heavy floors built for a large Glub (Crown Summit keeps only the first): a crash floor where she smashes down through three crumbling levels swallowing a ladder of meals, then a spring floor where she bounces back up past a deadly flier to the warden.
- Run, variable jump, coyote time, jump buffering, the lunge (an air dash refreshed by landing or swallowing), lunge hops that keep their speed, spring pads, one-way ledges and spikes.
- The Hoard King waits atop Crown Summit with 8000000 power. Crowned grublings drop in and march to feed him; swallow them first, dodge his quaking leaps, and once you outweigh him he flees.
- Rolling power counter, swallow animations, close-call popups, growth and door banners, one chiptune per tower plus title and throne themes, and sound effects driven by RAM event flags.
- Speedrun timer counts frames from START to the Hoard King's last gulp, with a split for every tower.

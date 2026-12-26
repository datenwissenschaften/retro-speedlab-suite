# Changelog

## 3.0.1

- The story shows why Kit must beat the Mawsprocket: it hides Hob's crown gear.
- The intro shows the gear gone from its shaft and the Mawsprocket hiding it; the outro rolls the gear free once the iron falls, and the last line says Bread Day is on. Gameplay is unchanged, so every 3.0.0 run replays frame for frame.

## 3.0.0

- Kit has a story now: an intro shows why she runs, and an outro shows the mill sing again.
- The intro opens in Room 6 of my lab: Kit never could jump, Miller Hob took her in, and the Mawsprocket chewed his crown gear loose the night before Harvest Bread Day. The outro drops the iron, waits with Hob by the still wheel, then the chimes ring Kit's theme and he gives her his cap. It ends on the lab front with her window lit, to a fanfare on her theme.
- START or A skips the intro at once, and a fresh START or A in the outro jumps straight to your time.
- The clock starts with the intro, so every input after START moves: 2.x runs no longer replay, and a fresh board opens.

## 2.0.4

- Ghost runs and death markers now show on games.retrospeedlab.com.
- The cartridge tells the player where Kit is, where the screen looks and when Kit goes down, for ghost runs and death markers on games.retrospeedlab.com. Gameplay is unchanged, so every 2.0.3 run replays frame for frame.

## 2.0.3

- Kit is bigger: a 10 by 16 miner with a gold hard hat, goggles, a red scarf and teal overalls. Her hitbox is unchanged.
- The ballast weights have faces: furrowed brows and gritted teeth, glowing red when they slam.
- The rooms are furnished: barrels in the Sump Cellars, crates in the Ballast Yard, sacks in the Belt Mills, spare cogs in the Grinder Halls, lanterns in the Glass Flues and banners in the Crown, with hooks and lamps hanging from the ceilings.
- Gameplay is unchanged, so every 2.0.2 run replays frame for frame.

## 2.0.2

- The title screen names the collection RetroSpeedLab24.

## 2.0.1

- The LAB24 title screen: the logo, one line about the game, Kit falling up and down with her iron, PRESS START, and an ENDLESS badge once endless is unlocked. The control line and the lock notice are gone.
- The Cistern teaches running and flipping on a card that shows until Kit has flipped twice, then goes.
- The Sump Cellars intro has a new line.
- Gameplay is unchanged, so every 2.0.0 run replays frame for frame.

## 2.0.0

- A five-minute run: 16 new rooms, 52 in all. Every area runs on past its old last room through rooms of three stacked halls, run one way, then back, then on again, with the area's own trick: spike stairs in the Sump Cellars, latches and an iron bridge in the Ballast Yard, belts on every floor and ceiling in the Belt Mills, saws in every hall of the Grinder Halls, and iron that bores its own way up through glass in the Glass Flues. The Crown climbs three more rooms that mix them all before the Mawsprocket.
- Old routes no longer replay, so the highscore board starts fresh.

## 1.2.0

- Endless mode: rooms built on the fly, forever, from the game's own blocks: spike strips on the floor or ceiling, wall pillars, conveyor belts, grinder saws sweeping the whole corridor, saws rolling along a lane and iron weights bridging spiked pits. Each run takes a seed when it starts, so runs differ, and the same inputs always build the same rooms.
- Every block leaves one lane open and sits between rest strips where Kit can stop and flip, so every level can be cleared; a bot checks that through the real rules.
- The ramp, capped at level 17: two rooms at first, then three and four, tighter rest strips, wider spikes, faster grinders, belts with spikes over them, fewer bells, and new blocks unlocking as you go.
- Kit has three lives, gains one per level cleared (at most five) and loses one per death; the last one ends the run on an ENDLESS OVER screen with the levels cleared, then ENTER returns to the title.
- The HUD shows ENDLESS with the levels cleared, the time and the lives; banners name each room, like E4-2.
- Unlock it by winning the campaign once: the browser remembers it, and the desktop player keeps it in `~/.lab24/unlocked.json`. Then SHIFT (SELECT) on the title starts an endless run; until then the title says WIN ONCE TO UNLOCK ENDLESS.
- The campaign is unchanged, so every 1.1.1 run replays frame for frame.

## 1.1.1

- The collection is now LAB24, 24 games in total: the title screen says LAB24 #6.
- Gameplay is unchanged, so every 1.1.0 run replays frame for frame.

## 1.1.0

- UP flips gravity up and DOWN flips it down, from a floor or a ceiling, as well as X; the title's control line says so.
- The Sump Cellars banner names the real key: X FLIPS GRAVITY.
- X starts the game from the title as well as ENTER, and the title says PRESS X OR ENTER.
- The win screen waits two seconds before PRESS ENTER returns to the title, so the final time is never skipped by accident.
- The speedrun states read naturally on the stream: "Clear Sump Cellars" to "Clear Glass Flues", then "Defeat the Mawsprocket".
- Gameplay without UP or DOWN is unchanged, so every 1.0.0 run replays frame for frame.
- The stream shows viewers only the memory that tells the story, with readable labels: Area and Room (counted from 1, as on the HUD), deaths and Kit's position; internal codes like the mode stay hidden.

## 1.0.0

- Kit the ballast-runner cannot jump; A flips gravity whenever she stands on a floor or a ceiling.
- Every iron weight in a room falls the way she falls: it bridges spike pits, presses plates that open gates, smashes glass and crushes anyone beneath it.
- Six areas and 36 rooms: Sump Cellars, Ballast Yard, Belt Mills, Grinder Halls, Glass Flues and The Crown.
- Spikes, conveyor belts, cogs on tracks, bells that save the room, gates, plates and glass.
- The Mawsprocket finale: drop the iron on it six times while it spits rolling cogs.
- Instant respawns, a death counter, flip trails, room banners, area splits and a song per area.

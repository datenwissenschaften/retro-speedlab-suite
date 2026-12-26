# Changelog

## 2.0.0

- Parry has a story now: an intro shows why she climbs, an outro shows who was listening.
- The intro opens in Room 3 of my lab, the roof hangar: the Swiftlet was Captain Ada's once, and Parry promised to reach the Zenith and whistle Ada's tune over the radio.
- The outro waits with Ada on her quiet porch until the radio plays her tin whistle from the top of the sky, then ends on the lab front with Parry's window lit, to a fanfare on her theme.
- START or A skips the intro at once, and a fresh START or A in the outro jumps straight to your time.
- The clock starts with the intro, so every input after START moves: 1.x runs no longer replay, and a fresh board opens.

## 1.2.6

- Ghost runs and death markers now show on games.retrospeedlab.com.
- The cartridge tells the player where the Swiftlet flies, where the screen looks and when the Swiftlet goes down, for ghost runs and death markers on games.retrospeedlab.com. Gameplay is unchanged, so every 1.2.5 run replays frame for frame.

## 1.2.5

- The game is now called Parry Swift, on the title screen and everywhere it is listed.

## 1.2.4

- The Swiftlet is a swift again: a blue bird with sickle wings, a pale throat and a forked tail, trailing a wake of air instead of a jet flame. The life icons match.
- One rising sky from dawn to the stars: a peach dawn under the Dawn Shelf, dusk clouds through the Laser Lattice, a high blue cloud reef instead of an underwater one, then the storm, the orbit and the nebula.
- Gameplay is unchanged, so every 1.2.3 run replays frame for frame.

## 1.2.3

- The title screen names the collection RetroSpeedLab24.

## 1.2.2

- The LAB24 title screen: the logo, one line about the game, the swift parrying a pod's shot, PRESS START, and an ENDLESS badge once endless is unlocked. The control list and the lock notice are gone.
- Dawn Shelf teaches fire and the parry ring on cards that show once, where they matter, then go.
- The stage intros and the speedrun splits name the stage (Dawn Shelf, Laser Lattice, …) instead of STAGE 1 to 6; the last stage is now Zenith Gate.
- New stage mottos and a new ending, shown on a solid panel.
- Gameplay is unchanged, so every 1.2.1 run replays frame for frame.

## 1.2.1

- Gunners below the ship shoot back: darters, pods and turrets aim at the ship from anywhere on screen unless it is within 16 pixels of their height. Before, a foe only fired while it sat at least 16 pixels above the ship, so hugging the top edge silenced every gunner in the stage and left only the boss to dodge.
- Lancers and shells still fire straight down, only while they are above the ship. Endless levels follow the same rule.
- The full route replays frame for frame; runs that hid at the top edge do not.

## 1.2.0

- Endless mode: an endless run of generated stages, each ending with a boss. Every level is stitched from 400-pixel wave chunks cut from the six campaign stages, shuffled and sometimes mirrored, and placed back to back by a seeded generator: level n is a pure function of the run seed (taken from the title's RNG and frame counter when SELECT is pressed) and n, so the same inputs always fly the same run. The level's home stage picks the backdrop, the music, the motto and the boss.
- The ramp: every two levels add one more campaign stage's chunks and bosses to the pool, the level grows from three chunks to seven, and the breathing room between chunks shrinks from 160 pixels to none; it caps at level 10. A chunk is moved further back until no 200-pixel stretch holds more foes than the campaign's busiest one and every fence gap is reachable at the base scroll speed, so every level stays fair.
- The HUD shows ENDLESS with the levels cleared where the stage clock sits, next to the score; each level opens with ENDLESS LEVEL n, and the endless game-over screen shows the levels cleared and the score until ENTER returns to the title.
- Unlock it by winning the campaign once: the browser remembers it, the desktop player keeps it in `~/.lab24/unlocked.json`. Then SHIFT (SELECT) on the title starts an endless run; the title says WIN ONCE TO UNLOCK ENDLESS until then.
- RAM layout: unlock 0x50, endless flag 0x51, run seed 0x52 (word), levels cleared 0x54 (word).
- The campaign is unchanged, so every 1.1.1 run replays frame for frame.

## 1.1.1

- The collection is now LAB24, 24 games in total: the title screen says LAB24 #3.
- Gameplay is unchanged, so every 1.1.0 run replays frame for frame.

## 1.1.0

- X starts the game from the title as well as ENTER, and the title says PRESS X OR ENTER.
- The win screen says PRESS ENTER, the key that returns to the title.
- The speedrun states read naturally on the stream: "Clear Dawn Shelf" to "Clear Orbit Yard", then "Defeat the Zenith".
- Gameplay is unchanged, so every 1.0.0 run replays frame for frame.
- The stream shows viewers only the memory that tells the story, with readable labels: Stage (counted from 1), lives and chain; internal codes like the mode stay hidden.

## 1.0.0

- First release of Parry Swift, LAB50 #3, a vertical-scrolling shooter.
- Swiftlet's twin gun is weak, but its parry ring (X) catches any enemy bullet that reaches it and flings it back at the nearest foe for heavy damage. Kills and parries build a chain, and the chain raises the scroll speed.
- Five stages and a final boss stage, each built around one new idea:
  1. Dawn Shelf: parry the pods' shots.
  2. Laser Lattice: parried shots cut fences, and lancers drop needles.
  3. Shell Reef: armoured shells crack only from parries.
  4. Ion Storm: storm cells call lightning, and Swiftlet can parry the bolt itself.
  5. Orbit Yard: homing mines whose blasts chain into each other.
  6. Zenith: a three-phase final boss that combines every idea.
- Six bosses: Thistle Baron, Lattice Loom, Carapex, Thunderhead, Minewright and Zenith. Each one ends its stage when it falls.
- HUD shows the score, the stage split timer, lives, parry readiness, the chain, a rush meter for the scroll speed and a boss bar. The win screen shows the final time and the split of every stage.
- A chiptune theme for each stage, plus the title, boss and final themes, three jingles and fifteen sound effects. Effects play on channel 3, so they never cut the music.
- RAM layout: header fields from 0x00, ship 0x28, boss 0x30, parry 0x40, foes 0x100, shots 0x200, bullets 0x240, lanes 0x360, sparks 0x380, popups 0x400, splits 0x430. New header fields go after 0x45 (the parry count is a word at 0x44); new tables go after 0x442.

# Changelog

## 3.0.0

- Pim has a story now: four hoglets need him, so bedtime waits until the rust is beaten.
- The intro opens in Room 4 of my lab: Pim oils the last pipe, plays his harmonica for Mrs Bristle the hedgehog and her four hoglets, and the rust comes over the orchard wall with Ferrox behind it.
- The outro waits with Pim by an empty nest at dawn, then his harmonica tune brings the hoglets home, and it ends on the lab front with window 4 lit, to a fanfare on his theme.
- START or A skips the intro at once, and a fresh START or A in the outro jumps straight to your time. SELECT for endless skips the story.
- The clock starts with the intro, so every input after START moves: 2.x runs no longer replay, and a fresh board opens.

## 2.0.5

- Felling Ferrox with a zap or blast that also hits its crew no longer crashes the game. Gameplay is otherwise unchanged, so every 2.0.4 run replays frame for frame.

## 2.0.4

- Ghost runs and death markers now show on games.retrospeedlab.com.
- The cartridge tells the player where the build cursor is, where the screen looks and when the keep loses a lock, for ghost runs and death markers on games.retrospeedlab.com. Gameplay is unchanged, so every 2.0.3 run replays frame for frame.

## 2.0.3

- The field is the drum: each row is a stave of its own that rolls with the guns when the keep turns, the drum darkens as it curves away at the top and bottom, and a brass end cap rims its edge. The checkered lawn is gone.
- Gameplay is unchanged, so every 2.0.2 run replays frame for frame.

## 2.0.2

- The title screen names the collection RetroSpeedLab24.

## 2.0.1

- The LAB24 title screen: the logo, one line about the game, the drum turning a gun onto a nibbler, the rust parade, PRESS START, and an ENDLESS badge once endless is unlocked. The control lines and the lock notice are gone.
- Brass Meadow teaches planting, switching cards, turning the drum and calling a wave on cards that show once, where they matter, then go.
- The field intros, the game-over screen and the speedrun splits name the field (Brass Meadow, Copper Orchard, …) instead of STAGE 1 to 6.
- New field mottos and a new ending, shown on a solid panel.
- Gameplay is unchanged, so every 2.0.0 run replays frame for frame.

## 2.0.0

- A five-minute siege: every stage brings more rust. Brass Meadow closes with a sixth wave of nibblers; Copper Orchard, Foundry Yard, Moonlit Gears and Gutter Storm each march on for two more waves, bigger and faster than any before them; and in The Rust Heart two mixed waves of helmbugs, skippers and brutes come before Ferrox wakes.
- When the field already holds 32 foes, the next one waits at the gate until a foe falls, and Ferrox calls no crew while it is full.
- Endless mode is unchanged: every field still draws five waves from the campaign's first five.
- Old routes no longer replay, so the highscore board starts fresh.

## 1.2.0

- Endless mode. Win the campaign once to unlock it; the browser remembers the unlock, the desktop player keeps it in `~/.lab24/unlocked.json`. Then SELECT (Shift) on the title starts an endless run. The title says SHIFT: ENDLESS MODE once it is unlocked and WIN ONCE TO UNLOCK ENDLESS before.
- Every endless field is generated on the fly from a run seed taken from the title's frame counter and the last run's timer when SELECT is pressed, so runs differ but the same inputs always give the same run. Field n is a pure function of the seed and n: its five waves are the campaign's own waves (Brass Meadow to Gutter Storm, never Ferrox), each drawn from the stages the ramp allows, mirrored and rotated across the lanes. The backdrop and the music tour the six stages in turn.
- The ramp: the waves come from Brass Meadow on the first fields and climb one stage every two fields up to Gutter Storm on field 9; from there the foes march in faster, down to 64% of the campaign's spacing on field 21, the starting cogs fall from 500 to 400 and the rest between waves from 600 to 480 frames. Every field has all five cards, three fresh locks and fits the foe table.
- The HUD shows ENDLESS with the fields cleared and the score under the card tray; each field opens with FIELD n, its stage, its foe count and the score, and closes with FIELD CLEAR. When the gate falls, the endless game-over screen shows the fields cleared, the score and the time, and ENTER returns to the title, still unlocked.
- New RAM: the unlock at 0x37, the endless flag at 0x38, the run seed as a word at 0x39 and the fields cleared as a word at 0x3B.
- The campaign is unchanged, so every 1.1.1 run replays frame for frame.

## 1.1.1

- The collection is now LAB24, 24 games in total: the title screen says LAB24 #4.
- Gameplay is unchanged, so every 1.1.0 run replays frame for frame.

## 1.1.0

- The drum turns with Z held and UP or DOWN pressed, one lane that way. The cursor stays put while Z is held, so turning up no longer moves it; Z alone no longer turns.
- The title's control lines name the real keys: ARROWS AIM, X PLANT, SHIFT CARD, Z+UP/DOWN TURN THE DRUM, ENTER CALL.
- X starts the game from the title as well as ENTER, and the title says PRESS X OR ENTER.
- The win screen says PRESS ENTER, the key that returns to the title.
- The speedrun states read naturally on the stream: "Clear Brass Meadow" to "Clear Gutter Storm", then "Defeat Ferrox".
- The stream shows viewers only the memory that tells the story, with readable labels: Stage (counted from 1), locks, wave and cogs; internal codes like the mode stay hidden.

## 1.0.0

- First release of Drumfort, LAB50 #4, a lane-defense game.
- The keep's garrison sits on a turning drum: Z turns every row one lane down, Z+UP one lane up. Every gun swings with it, so one strong row can be spun onto whichever lane is in trouble. Kills in the moment after a turn are spin kills and pay double cogs.
- Five cards bought with cogs: Winder (makes cogs), Corker (fires corks down its lane), Bulwark (a wall), Sparker (a zap that pierces helmets and hits everything near it) and Fuse (a bomb that blasts three lanes).
- Six rust foes: Nibbler, Scuttler (fast), Helmbug (helmet stops corks), Skipper (hops lanes), Brute (tough) and Ferrox, the final boss, who leaps to the lane with the fewest guns and crushes everything it walks into.
- Six stages: Brass Meadow, Copper Orchard, Foundry Yard, Moonlit Gears, Gutter Storm and The Rust Heart. Each opens one new card or foe.
- START calls the next wave early and pays cogs for the time left on the countdown. The gate has three locks per stage; a foe that reaches it breaks one.
- HUD shows cogs, the card tray, the locks, the stage split, the wave countdown with the call bonus and the boss bar. The win screen shows the final time, every stage split, kills, spin kills, early calls and drum turns.
- A chiptune theme for the title and every stage, three jingles and nineteen sound effects on channel 3.
- RAM layout: header from 0x00 (sound events are a triple at 0x15, cogs a word at 0x18), foes 0x100, garrison 0x2A0, shots 0x3B0, sparks 0x450, popups 0x4C8, flyers 0x4FA, zaps 0x522, splits 0x548. New header fields go after 0x36; new tables go after 0x55A.

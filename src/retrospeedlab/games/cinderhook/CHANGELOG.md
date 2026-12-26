# Changelog

## 3.0.0

- Flick's story: she promised Arlo, new in town, a green rocket at midnight.
- The intro plays after START or A: Room 7 of my lab with no ceiling, Arlo alone on his doorstep, the green rocket that whistles Flick's tune, 11:55 and Flick late again, the Douser soaking every lantern and rocket, the burning rope, five dark rooftops, and the launch spire where the Douser sits by Arlo's rocket. A fresh START or A skips it at once.
- The outro plays after the Douser falls: the lanterns burn again, Arlo waits alone at 11:59, the rocket whistles up and bursts green, the kids crowd round and Arlo saves Flick a seat. The last shot is my lab with window 7 lit, on a fanfare of her tune. A fresh press jumps to the time.
- Flick's boots are whole again on the sprite sheet.
- A on the title now starts the game too. Every input after START shifts by the skip press, so 2.x runs no longer replay and the board starts fresh.

## 2.0.4

- Ghost runs and death markers now show on games.retrospeedlab.com.
- The cartridge tells the player where Flick is, where the screen looks and when Flick goes down, for ghost runs and death markers on games.retrospeedlab.com. Gameplay is unchanged, so every 2.0.3 run replays frame for frame.

## 2.0.3

- Flick is bigger: a 12 by 18 matchstick with a glowing head, a teal festival poncho and two-tone limbs. Her hitbox is unchanged.
- The sky is dressed for the festival: festival bunting strings from anchor to anchor, and a paper lantern hangs under every hook ring.
- Gameplay is unchanged, so every 2.0.2 run replays frame for frame.

## 2.0.2

- The title screen names the collection RetroSpeedLab24.

## 2.0.1

- The LAB24 title screen: the logo, one line about the game, Flick swinging big on her burning rope, PRESS START, and an ENDLESS badge once endless is unlocked. The control lines and the lock notice are gone.
- Kiln Roofs teaches hooking, flinging and the burning rope on cards over her first three hooks, then they go.
- Stage intros say 1 OF 6 above the course name instead of STAGE 1 OF 6; Kiln Roofs has a new line.
- Gameplay is unchanged, so every 2.0.0 run replays frame for frame.

## 2.0.0

- A five-minute run: after its first stretch every rooftop stage runs on through its own roofs again, the gaps between them mirrored, with more braziers to light, so each stage closes on its hardest swings a second time. The later the stage, the longer its encore: Bellows Yard and Storm Belfry run nearly twice as far.
- The Douser takes nine fast flings instead of six, and spits faster and wider with every hit.
- Room for up to 128 hooks per stage.
- Endless mode still stitches its levels from the first stretch of each stage, so every endless level is built as before.
- Old routes no longer replay, so the highscore board starts fresh.
- Old routes no longer replay, so the highscore board starts fresh.

## 1.1.0

- Endless mode: an endless run of generated levels next to the campaign. Each level is stitched from rooftop sections cut out of the five campaign stages (from one safe roof to the next) and picked by a seeded generator, so the same run seed and level number always build the same level; the seed is taken from the title screen the moment the run starts.
- Joins only go level or downhill, so every landing a section was built for still lands, and every section is checked to be crossable from a standstill with the real rules.
- The ramp: levels grow from 3 to 8 sections, new hazards arrive in campaign order (lanterns, water, updrafts, tearing hooks) until the early roofs drop out, and braziers thin out to every fourth section. Everything is capped from level 11 on.
- Flick has 3 lives in endless and wins one back for every level cleared, up to 5. The HUD shows ENDLESS with the levels cleared and the lives left; running out of lives shows an endless game over with the levels cleared, and ENTER returns to the title.
- How to unlock it: win the campaign once. The browser remembers it and the desktop player keeps it in `~/.lab24/unlocked.json`; then press Shift (SELECT) on the title.
- The campaign is unchanged, so every 1.0.1 run replays frame for frame.

## 1.0.1

- The collection is now LAB24, 24 games in total: the title screen says LAB24 #7.
- Gameplay is unchanged, so every 1.0.0 run replays frame for frame.

## 1.0.0

- Flick the matchstick acrobat fires her hook at rings and lanterns, swings while X is held and flings herself on release.
- The twist: the rope is her own fuse. It burns shorter every frame she hangs, reeling her up and spinning her faster, but a burnt-down fuse reaches less far and snaps at the hook.
- Landing on a roof or grabbing a fuse spool winds the fuse back up; the flame on her head and the FUSE bar show how much is left.
- Aim assist picks the best anchor in the aimed direction; UP aims steeper, DOWN flatter, and a pressed hook waits a few frames for an anchor to come in reach.
- Six stages: Kiln Roofs, Lantern Lane (drifting lanterns), Gutterworks (drips and spouts), Bellows Yard (hot updrafts), Storm Belfry (rope-tied hooks that tear) and Douser Spire.
- The Douser finale: a rain-cistern that spits water; fling into it fast six times, slow touches only bounce.
- Braziers are checkpoints and light up with fireworks; chain counters, popups, a stage progress track, splits and a song per stage.

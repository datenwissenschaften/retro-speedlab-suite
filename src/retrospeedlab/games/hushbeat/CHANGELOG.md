# Changelog

## 2.0.3

- Ghost runs and death markers now show on games.retrospeedlab.com.
- The cartridge tells the player where Juno is, where the screen looks and when Juno is busted, for ghost runs and death markers on games.retrospeedlab.com. Gameplay is unchanged, so every 2.0.2 run replays frame for frame.

## 2.0.2

- The title screen names the collection RetroSpeedLab24.

## 2.0.1

- The LAB24 title screen: the logo, one line about the game, Juno sneaking across the roofs with a guard's lamp behind her, PRESS START, and an ENDLESS badge once endless is unlocked. The control lines and the lock notice are gone.
- Pawnshop Row teaches stepping, dashing and the speeding song on cards that go once Juno has pocketed her first two pieces of loot.
- A new ending, CROWN TAKEN, on a solid panel.
- Gameplay is unchanged, so every 2.0.0 run replays frame for frame.

## 2.0.0

- A skilled run now takes about five minutes. Every heist gains a fourth room, 24 rooms in all, the same every power-on.
- Pawnshop Row ends in The Strongroom, four guards walking a split vault. The Velvet Gallery ends under The Skylight, four lamps and a guard over curtains and a long rug. The Clockwork Bank ends at The Time Lock, eight lasers on staggered beats around the gold chamber. The Opera Cellars end on The Trapdoor Stage, four cameras, a lamp and a guard among the racks. Glasshouse Manor ends in The Palm Dome, guards who see through the glass cases. Maestro's Spire climbs The Belfry, two full-width laser bars under a turning camera, before the Grand Podium.
- Endless mode draws from the new rooms too.
- Old recorded runs no longer replay, so the highscore board starts fresh.

## 1.1.0

- Endless mode: an endless string of generated heists next to the campaign. Each level picks two to four of the campaign's rooms from a sliding window of heists, mirrors each one across, upside down or both, and keeps its guards, lamps, lasers, cameras, theme, prize and song. The layout of level n follows from the run seed in RAM, taken from the title's clock when you start, and n, so the same inputs always play the same run.
- The ramp: two rooms per level at first, three from level 4 and four from level 7; the window of heists moves one heist harder every two levels until it holds the last three heists at level 9; the song starts one tempo step faster every two levels, from 100 BPM up to 150 BPM at level 13, where the ramp stops. Every treasure still speeds the song up. The Grand Podium stays in the campaign.
- Three busts end the run, and every level cracked forgives one. The HUD shows ENDLESS with the levels cleared, the busts out of three and the haul; the game-over screen shows the levels cleared, the haul, the best streak and the time, and Enter returns to the title.
- Win the campaign once to unlock it: the browser remembers it, the desktop player keeps it in `~/.lab24/unlocked.json`. Then press Shift (SELECT) on the title.
- The campaign is unchanged, so every 1.0.1 run replays frame for frame.

## 1.0.1

- The collection is now LAB24, 24 games in total: the title screen says LAB24 #9.
- Gameplay is unchanged, so every 1.0.0 run replays frame for frame.

## 1.0.0

- Juno the cat burglar steps one tile per beat; the song's clock in RAM moves her and every guard, lamp, laser and camera.
- Loot speeds up the song: every treasure raises the tempo from the next bar, from 100 BPM up to 225, so a greedy route is quicker but harder.
- Six heists and 18 rooms: Pawnshop Row, Velvet Gallery, Clockwork Bank, Opera Cellars, Glasshouse Manor and Maestro's Spire.
- Guards with lanterns, sweeping lamps, laser gates on beat patterns, turning cameras, curtains and plants to hide in, glass cases that hide nothing.
- A fair timing window with early buffering, a PERFECT and GOOD judge, an off-beat trip that costs the next beat, and a dash that leaps two tiles once a bar.
- The Grand Podium finale: steal three notes under the Maestro's glare while every theft makes him conduct faster, then take his crown and run.
- A beat track with incoming markers, streaks, close-call and hidden pop-ups, tempo banners, busts, heist splits and a chiptune per heist that changes tempo bar by bar.

# Changelog

## 3.0.0

- Tumbler has a story now: an intro shows why she bites through every lock in the keep.
- The intro opens by Room 12 of my lab: the Lockwarden steals her key ring and locks every door, and Smudge the cat is left out in the snow while her kittens wait inside. Only the whole ring opens Smudge's door, so Tumbler bites her way to the Lockwarden. The outro brings the ring home, opens the door for Smudge and ends on the lab front with window 12 lit, to a fanfare on the title theme.
- START or A skips the intro at once, and a fresh START or A in the outro jumps straight to your time.
- The clock starts with the intro, so every input after START moves: 2.x runs no longer replay, and a fresh board opens.

## 2.0.4

- Ghost runs and death markers now show on games.retrospeedlab.com.
- The cartridge tells the player where Tine is, where the screen looks and when Tine shatters, for ghost runs and death markers on games.retrospeedlab.com. Gameplay is unchanged, so every 2.0.3 run replays frame for frame.

## 2.0.3

- The debug grid is gone: every floor has its own ground, flagstones in the Gatehouse Cellar, riveted plates in the Rust Halls, a checkerboard in the Waxworks, foundry sand in the Bellfoundry, planks in the Vault of Hinges and a red carpet in the Warden's Crown.
- Every floor has its emblem set into the middle of each room: a compass rose, a gear, a ring of candles, a bell mold, a vault dial and a crown. Torches burn along the top walls.
- Mites are rust ticks with key-tooth ridges on their backs instead of a plain blob.
- Gameplay is unchanged, so every 2.0.2 run replays frame for frame.

## 2.0.2

- The title screen names the collection RetroSpeedLab24.

## 2.0.1

- The LAB24 title screen: the logo, one line about the game, Tine bobbing over the keep's floor, PRESS START, and an ENDLESS badge once endless is unlocked. The control line and the lock notice are gone.
- The Gatehouse Cellar teaches the bite, the dash and the price of a locked door on cards that show once, where they matter, then go.
- A new title line and win heading; the Vault of Hinges line is rewritten.
- Gameplay is unchanged, so every 2.0.0 run replays frame for frame.

## 2.0.0

- A five-minute run: every floor fills the whole four by four room grid, sixteen rooms that wind back and forth down to the stairs. The new rooms carry each floor's own foes, more trap rooms the deeper Tine goes, and a few loose teeth.
- Locked doors still trade teeth for rooms: the Gatehouse Cellar's lock skips four rooms, later floors offer short cuts past a bend, and the Vault of Hinges locks the way in and the way out.
- The Warden's Crown winds through fifteen rooms of peepers, lockjaws and padlocks before the Lockwarden's throne.
- Old routes no longer replay, so the highscore board starts fresh.

## 1.0.1

- Shattering also hands back the relics taken on that floor, so a shatter can no longer keep one altar relic and take the other one too.

## 1.0.0

- Tine is a living brass key in a locked keep. Her teeth are her health and her keys: a hit snaps one off, every locked door takes one, and a blank key shatters on the next hit. A blank key grinds a new tooth in eight seconds, so no floor ever locks her in. Up to seven teeth, shown on her shaft and in the HUD.
- Bite (X) is a short lunge that also snaps pins out of the air; dash (Z) is a burst of speed that makes her untouchable and carries her over spikes. Inputs are buffered for a few frames.
- Six hand-built floors on a room grid, the same every power-on: Gatehouse Cellar, Rust Halls, Waxworks, Bellfoundry, Vault of Hinges and Warden's Crown. Each floor offers routes that trade teeth for rooms, and a minimap shows the stairs, locked doors and rooms seen.
- Trap rooms bar their doors until every foe falls. Lint mites crawl, padlock shackles hop, keyhole peepers fire pins and lockjaws patrol. A foe may drop a loose tooth; the roll comes from the RNG in RAM, so timing changes the drops.
- Altars offer a choice of two relics: the Iron Fang bites twice as hard, the Spring Coil recharges the dash twice as fast, the Wax Mold opens one lock per floor for free, the Gilt Plate shrugs off the first hit in every room. A relic you already own gives two teeth instead.
- The finale: the Lockwarden, a crowned padlock that drifts, fires rings of pins, charges and calls mites. Its keyhole only opens while it winds up or lies dazed after charging into a wall, and only then can it be bitten.
- Shattering restarts the floor with at least three teeth. Floor splits, a chiptune per floor, and a win screen with the time, teeth, doors, foes and splits.
- Endless mode, unlocked by winning the campaign once and started with SELECT on the title: floors generated from the run seed in RAM, from five rooms on a three by three grid up to eleven rooms on four by four, with more locks, foes and trap rooms as you go, and an altar every third floor. Every floor reaches its stairs through at most one locked door, each cleared floor grows two teeth, and one shatter ends the run.

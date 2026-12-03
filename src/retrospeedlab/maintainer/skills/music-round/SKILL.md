---
name: music-round
description: Settle a music A/B round the lake has decided and start the next one, so each game's music gets better on its own. Use when the plan in the public API's /lakehouse/engagement shows a music_<slug>_r<n> experiment as decided.
---

# Music rounds

Players choose the games' music. A round runs one game's current theme against one challenger on games.retrospeedlab.com; a campaign play started with the music on votes for its take, and it counts as kept when the music is still on after two minutes. The lake decides on `kept_rate` and from then on serves the winner to every visit. Rounds run one game at a time.

## When a round is decided

The plan in the public API's `/lakehouse/engagement` lists `music_<slug>_r<n>` as `decided`, and its `/engagement/variants/visits/<any id>` serves every visit the same take: that take won.

## Settle it in one commit

1. In `src/retrospeedlab/games/<slug>/audio.py`, the winner becomes the theme: a winning challenger's voices replace the current ones of that slot, and the round's challenger leaves `TAKES`.
2. Start the next round in the same commit: the next challenger joins `TAKES` after `current`, and `src/retrospeedlab/experiments.py` replaces `music_<slug>_r<n>` with `music_<slug>_r<n+1>` whose variants are exactly `TAKES`. A new round always gets a new name, so its counts never mix with an earlier round's.
3. Bump the game's patch version in its `cartridge.py` and `src/retrospeedlab/games/collection.yaml`. Music lives outside RAM, so every old run replays and the board carries over; the release post tells players their times still count. The `CHANGELOG.md` entry opens with one sentence of at most 90 characters that the release post shows, such as `- Express Lane is the new Rooftop Run theme. A new take, Night Courier, is in the A/B test.`, then ends with `Gameplay is unchanged, so every <previous version> run replays frame for frame.`
4. Run the checks, among them `tests/games/test_takes.py` and the game's own tests.

## The next challenger

- Pip Express (`comet_courier`), Rooftop Run theme: Night Courier, then Parcel Shuffle. Their MML is in git commit bf575f9, `src/retrospeedlab/backend/music/takes.py`.
- After that, the next game in `collection.yaml` order, or the one whose Sound ratings are lowest once ratings exist; write the challenger for its first stage theme.
- A new take is original Pyxel MML with exactly three voices of equal length on channels 0 to 2, in the game's style, never a recreation of an existing song. Channel 3 stays the sound effects' own.
- When a game has no challenger left, its `TAKES` and `load_take` go, and so does its round.

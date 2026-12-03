# RetroSpeedLab music video

Cuts a full-length music video for `song.mp3` from the public AI record runs on api.retrospeedlab.com,
in the style of the RetroSpeedLab24 trailer. 1920x1080, 60 fps, H.264 CRF 12, AAC 320 kb/s, -14 LUFS.

## Inputs

- `song.mp3`: the song (its embedded `lyrics-eng` tag holds the lyrics).
- `data/`: `/games` and `/games/{slug}/speedrun` JSON. `runs/`: `/games/{slug}/run.mp4` (`movie.mp4` when a game has no win).
- `logo24/`: the RetroSpeedLab24 logo set. `logo/`: the Dr. Franke Datenwissenschaften logo from datenwissenschaften.com.
  Fonts and the emblem come from the backend and frontend repos.
- `sequence-export-*.mp4`: the lab sequence edited to the first chorus. `work/locate.py <video>` finds where a video's audio sits
  in the song (`SEQUENCE_AT`); the second chorus reuses it 100 beats later, cut at its third scene change.

## Steps

```bash
uv run --extra media python work/beats.py      # beat grid -> work/beats.json (run from the folder root)
uv run --extra media python work/downbeat.py   # which beat of four is the downbeat -> DOWNBEAT_PHASE in edl.py
uv run --extra media python work/lyrics.py cpu # Whisper word timings for every lyric word -> work/lyrics.json
./build.sh preview 12.0 80.5                   # stills at those seconds -> out/preview_*.png
./build.sh audio                               # song + finish SFX, mastered -> out/mix.wav
./build.sh video                               # frames -> out/video.mp4
./build.sh mux                                 # -> out/master.mp4
```

`work/edl.py` is the edit: every cut sits on a downbeat (`bar(n)`). `work/karaoke.py` draws the lyrics at the bottom, filling in
brass word by word as they are sung, and the CRT power-on that switches on the first line.
`work/masksheet.py` checks that the in-game timer masks still cover the timers after a game update.
For a new song: replace `song.mp3`, rerun beats and lyrics, then rewrite the shot list in `edl.py`.

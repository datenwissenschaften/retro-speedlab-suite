import json

import librosa
import numpy as np

y, sr = librosa.load("song.mp3", sr=22050, mono=True)
tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
b = np.array(beats)
k = np.arange(len(b))
slope, icpt = np.polyfit(k, b, 1)
print("bpm", 60 / slope, "first", b[:4], "resid", (b - (slope * k + icpt)).std(), "n", len(b))
oenv = librosa.onset.onset_strength(y=y, sr=sr, fmax=200)
ot = librosa.times_like(oenv, sr=sr)
vals = np.interp(b, ot, oenv)
for p in range(4):
    print("phase", p, vals[p::4].mean())
rms = librosa.feature.rms(y=y, hop_length=512)[0]
rt = librosa.times_like(rms, sr=sr, hop_length=512)
blocks = [20 * np.log10(rms[(rt >= a) & (rt < a + 2)].mean() + 1e-9) for a in np.arange(0, len(y) / sr, 2)]
print("2s blocks dB:", " ".join(f"{v:.0f}" for v in blocks))
json.dump(b.tolist(), open("work/beats.json", "w"))

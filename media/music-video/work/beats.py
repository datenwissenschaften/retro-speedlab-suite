import json

import librosa
import numpy as np

y, sr = librosa.load("song.mp3", sr=44100, mono=True)
_, beats = librosa.beat.beat_track(y=y, sr=sr, units="time", start_bpm=108.7, tightness=400)
b = np.array(beats)
d = np.diff(b)
k = np.arange(len(b))
slope, icpt = np.polyfit(k, b, 1)
res = b - (slope * k + icpt)
print(
    "n",
    len(b),
    "bpm",
    60 / slope,
    "median",
    np.median(d),
    "min",
    d.min(),
    "max",
    d.max(),
    "resid",
    res.std(),
    "first",
    b[:3],
    "last",
    b[-3:],
)
print("irregular", [(round(b[i], 2), round(d[i], 3)) for i in np.where(np.abs(d - np.median(d)) > 0.03)[0]])
oenv = librosa.onset.onset_strength(y=y, sr=sr, fmax=150, hop_length=256)
ot = librosa.times_like(oenv, sr=sr, hop_length=256)
v = np.interp(b, ot, oenv)
for p in range(4):
    print("phase", p, v[p::4].mean())
json.dump(b.tolist(), open("work/beats.json", "w"))

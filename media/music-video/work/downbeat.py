import json

import librosa
import numpy as np
import scipy.signal as ss

y, sr = librosa.load("song.mp3", sr=22050, mono=True)
beats = np.array(json.load(open("work/beats.json")))
hop = 512
mfcc = librosa.feature.mfcc(y=y, sr=sr, hop_length=hop, n_mfcc=20)
chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop)
frames = librosa.time_to_frames(beats, sr=sr, hop_length=hop)
features = np.vstack([librosa.util.sync(mfcc, frames), librosa.util.sync(chroma, frames) * 5])
features = (features - features.mean(1, keepdims=True)) / (features.std(1, keepdims=True) + 1e-9)
similarity = np.corrcoef(features.T)
k = 8
kernel = np.kron(np.array([[1, -1], [-1, 1]]), np.ones((k, k)))
novelty = np.array(
    [
        (similarity[i - k : i + k, i - k : i + k] * kernel).sum() if k <= i < len(similarity) - k else 0
        for i in range(len(similarity))
    ]
)
peaks, _ = ss.find_peaks(novelty, distance=8, prominence=np.percentile(novelty, 90) * 0.5)
for i in peaks:
    print(f"boundary beat {i - 1:4d} phase {(i - 1) % 4} t={beats[i - 1]:7.2f} novelty={novelty[i]:.0f}")
print("phase votes", np.bincount([(i - 1) % 4 for i in peaks], weights=novelty[peaks], minlength=4).round())
flux = librosa.onset.onset_strength(y=y, sr=sr, hop_length=256)
times = librosa.times_like(flux, sr=sr, hop_length=256)
accent = np.interp(beats, times, flux)
print("full-band accent by phase", [round(float(accent[p::4].mean()), 3) for p in range(4)])
low = librosa.onset.onset_strength(y=y, sr=sr, hop_length=256, fmax=120)
accent_low = np.interp(beats, times, low)
print("kick accent by phase", [round(float(accent_low[p::4].mean()), 3) for p in range(4)])

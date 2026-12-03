import subprocess
import sys

import numpy as np
from scipy.signal import fftconvolve

SR = 8000


def pcm(path: str) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, np.float32)


song, clip = pcm("song.mp3"), pcm(sys.argv[1])
score = fftconvolve(song, clip[::-1], mode="valid")
energy = np.sqrt(fftconvolve(song**2, np.ones(len(clip)), mode="valid").clip(1e-9) * (clip**2).sum())
corr = score / energy
best = int(np.argmax(corr))
print(f"clip starts at song {best / SR:.4f} s, correlation {corr[best]:.3f}, runner-up {np.sort(corr)[-200]:.3f}")
for a in range(0, len(clip) - SR * 2, SR * 2):
    seg = clip[a : a + SR * 2]
    window = song[best + a - SR // 4 : best + a + SR * 2 + SR // 4]
    local = fftconvolve(window, seg[::-1], mode="valid")
    print(f"  clip {a / SR:5.1f}s -> drift {(np.argmax(local) - SR // 4) / SR * 1000:+.1f} ms")

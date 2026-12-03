import re
import subprocess
import sys

import numpy as np
from edl import END, FPS, ROOT, SONG, duration_of, shots, source

SR = 48000
OUT = ROOT / "out"
SFX_SECONDS = 0.9
SFX_GAIN_DB = -12.0


def decode(path: str, start: float, length: float | None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.6f}", "-i", path]
    if length is not None:
        cmd += ["-t", f"{length:.6f}"]
    cmd += ["-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def music() -> np.ndarray:
    return decode(str(SONG), 0.0, None)


def sfx(mix: np.ndarray) -> None:
    gain = 10 ** (SFX_GAIN_DB / 20)
    for shot in (s for s in shots() if s.clock == "finish"):
        path = source(shot.slug)
        clip = decode(str(path), duration_of(path) - SFX_SECONDS, SFX_SECONDS)
        ramp = round(0.35 * SR)
        clip[:ramp] *= np.linspace(0, 1, ramp, dtype=np.float32)[:, None]
        clip[-round(0.01 * SR) :] *= np.linspace(1, 0, round(0.01 * SR), dtype=np.float32)[:, None]
        end = round(round(shot.kill * FPS) / FPS * SR)
        mix[end - len(clip) : end] += clip * gain


def run(args: list[str]) -> str:
    return subprocess.run(args, capture_output=True, text=True, check=True).stderr


def measure(path) -> tuple[float, float]:
    out = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"])
    integrated = float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", out)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[0-9.inf]+) dBFS", out)[-1])
    return integrated, peak


def write_wav(data: np.ndarray, path) -> None:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", str(path)],
        input=data.astype(np.float32).tobytes(), check=True,
    )  # fmt: skip


def master(mix_path, target_path, gain_db: float) -> None:
    chain = (
        f"volume={gain_db:.3f}dB,aresample=192000,"
        "alimiter=limit=0.82:attack=1:release=60:level=disabled:asc=1,aresample=48000"
    )
    run(["ffmpeg", "-v", "error", "-y", "-i", str(mix_path), "-af", chain, "-c:a", "pcm_f32le", str(target_path)])


def main() -> None:
    mix = music()
    total = round(round(END * FPS) / FPS * SR)
    mix = np.concatenate([mix, np.zeros((max(total - len(mix), 0), 2), np.float32)])[:total]
    if "--no-sfx" not in sys.argv:
        sfx(mix)
    raw, mastered = OUT / "mix_raw.wav", OUT / "mix.wav"
    write_wav(mix, raw)
    integrated, peak = measure(raw)
    print("raw", integrated, peak)
    gain = -14.0 - integrated
    for _ in range(4):
        master(raw, mastered, gain)
        integrated, peak = measure(mastered)
        print("mastered", round(gain, 3), integrated, peak)
        if abs(integrated + 14.0) <= 0.05:
            break
        gain += -14.0 - integrated


if __name__ == "__main__":
    main()

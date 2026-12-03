import json
import re
import subprocess
import sys
from difflib import SequenceMatcher

import numpy as np
from faster_whisper import WhisperModel

SR = 16000
INTRO_SECONDS = 16.0
MIN_WORD = 0.12


def lyric_lines() -> list[tuple[str, str]]:
    raw = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=lyrics-eng", "-of", "default=nw=1:nk=1", "song.mp3"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout  # fmt: skip
    section, lines = "", []
    for text in raw.splitlines():
        text = text.strip()
        if text.startswith("["):
            section = text.strip("[]")
        elif text:
            lines.append((section, text.replace("’", "'")))
    return lines


def norm(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower().replace("'", ""))


def heard_words(model: WhisperModel, audio: np.ndarray, prompt: str) -> list[tuple[str, float, float]]:
    segments, _ = model.transcribe(audio, word_timestamps=True, vad_filter=False, beam_size=5, initial_prompt=prompt)
    return [(norm(w.word), w.start, w.end) for s in segments for w in s.words if norm(w.word)]


def fill_gaps(times: list[list[float] | None]) -> list[list[float]]:
    known = [i for i, t in enumerate(times) if t is not None]
    filled = list(times)
    for i, t in enumerate(times):
        if t is not None:
            continue
        before = max((k for k in known if k < i), default=None)
        after = min((k for k in known if k > i), default=None)
        if before is None or after is None:
            raise ValueError(f"word {i} has no timed neighbour on both sides")
        start, stop = times[before][1], times[after][0]
        step = (stop - start) / (after - before)
        filled[i] = [start + (i - before - 1) * step, start + (i - before) * step]
    return [[a, max(b, a + MIN_WORD)] for a, b in filled]


def main() -> None:
    device = sys.argv[1]
    model = WhisperModel("medium.en", device=device, compute_type="float16" if device == "cuda" else "int8")
    pcm = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", "song.mp3", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    audio = np.frombuffer(pcm, np.float32)
    lines = lyric_lines()
    intro = heard_words(
        model, audio[: int(INTRO_SECONDS * SR)], ". ".join(text for section, text in lines if section == "Intro")
    )
    rest = heard_words(model, audio, "RetroSpeedLab, frame by frame, the fastest route in time.")
    heard = intro + [w for w in rest if w[1] >= INTRO_SECONDS]
    sung = [(norm(w), i, w) for i, (_, text) in enumerate(lines) for w in text.split()]
    times: list[list[float] | None] = [None] * len(sung)
    matcher = SequenceMatcher(a=[w for w, _, _ in sung], b=[w for w, _, _ in heard], autojunk=False)
    for block in matcher.get_matching_blocks():
        for k in range(block.size):
            times[block.a + k] = list(heard[block.b + k][1:])
    print("matched", sum(t is not None for t in times), "of", len(sung))
    timed = fill_gaps(times)
    out = [{"section": section, "text": text, "words": []} for section, text in lines]
    for (_, line, word), (start, end) in zip(sung, timed):
        out[line]["words"].append({"word": word, "start": round(start, 3), "end": round(end, 3)})
    for line in out:
        line["start"], line["end"] = line["words"][0]["start"], line["words"][-1]["end"]
        print(
            f"{line['start']:7.2f} {line['end']:7.2f} "
            + " ".join(f"{w['word']}@{w['start']:.2f}" for w in line["words"])
        )
    json.dump(out, open("work/lyrics.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()

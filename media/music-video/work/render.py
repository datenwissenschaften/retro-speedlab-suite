import io
import subprocess
import sys
from functools import cache
from pathlib import Path

import numpy as np
import resvg_py
from edl import (
    BRASS,
    DISPLAY,
    END,
    FINAL_HIT,
    FINISH_MASKS,
    FPS,
    GREEN,
    IVORY,
    MASKS,
    MUTED,
    PREVIOUS,
    RECORD,
    ROOT,
    SEQUENCE,
    TITLE,
    WALL_FROM,
    WALL_ORDER,
    Cue,
    Shot,
    bar,
    duration_of,
    frame,
    shots,
    source,
)  # fmt: skip
from karaoke import draw_lyrics, last_call, powered
from PIL import Image, ImageDraw, ImageFilter
from text import INK, MINT, H, W, cue_state, ease, faded, stamp

WINE = np.array([50, 25, 35], np.float32)
HUD_X = 80
OUT = ROOT / "out"
LOGO = Path(__file__).resolve().parents[3] / "web" / "branding" / "logo.png"
TITLE_EMBLEM = 360
LOCKUP = (ROOT / "logo24" / "retrospeedlab24-primary.svg").read_text()
TITLE_LOCKUP, END_LOCKUP = 1240, 1400
TITLE_TOP = 214
END_TOP = 330
WALL_COLUMNS = 6
WALL_X = (W - WALL_COLUMNS * 264 + 8) // 2
WALL_Y = (H - 4 * 248 + 8) // 2
CHORUS_LOCKUP, CHORUS_TOP = 1150, 250
SIDE_X, SIDE_Y = W - 768 - 100, 120
STAGE_X, STAGE_Y = (W - 768) // 2, 50
STAGED = ("stage", "power")
HUD_TOP, HUD_BOTTOM = (110, 182, 222), (900, 972, 1012)
COMPANY_LOGO = ROOT / "logo" / "datenwissenschaften-logo-white.webp"
CREDIT_TOP = 440

_ROWS = np.arange(H, dtype=np.float32)
_COLUMNS = np.arange(W, dtype=np.float32)
SEQUENCE_GRADE = (
    (1 - 0.45 * np.exp(-(((_ROWS - CHORUS_TOP - 80) / 190) ** 2)) - 0.72 * np.clip((_ROWS - 640) / 320, 0, 1) ** 1.5)[
        :, None, None
    ]
    * (1 - 0.35 * ((_COLUMNS - W / 2) / (W / 2)) ** 2)[None, :, None]
    * np.array([0.92, 0.84, 0.80], np.float32)
)


def reader(path: Path, start: float, count: int, size: tuple[int, int], crop: bool):
    scale = f"scale={size[0]}:{size[1]}:flags=area"
    vf = f"crop=512:480:0:0,{scale}" if crop else scale
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(start, 0):.4f}", "-i", str(path), "-vf", vf,
           "-frames:v", str(count), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]  # fmt: skip
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    nbytes = size[0] * size[1] * 3
    last = None
    for _ in range(count):
        data = proc.stdout.read(nbytes)
        if len(data) == nbytes:
            last = np.frombuffer(data, np.uint8).reshape(size[1], size[0], 3).copy()
        if last is None:
            raise RuntimeError(f"no frames from {path} at {start}")
        yield last
    proc.stdout.close()
    proc.wait()


def mask_fills(slug: str, native: np.ndarray) -> list[tuple]:
    return mask_fills_boxes(MASKS.get(slug, []), native)


def mask_fills_boxes(boxes: list[tuple], native: np.ndarray) -> list[tuple]:
    fills = []
    for x, y, w, h in boxes:
        region = native[y : y + h, x : x + w].reshape(-1, 3)
        colors, counts = np.unique(region, axis=0, return_counts=True)
        fills.append(((x, y, w, h), colors[counts.argmax()]))
    return fills


def masked(native: np.ndarray, fills: list[tuple]) -> np.ndarray:
    for (x, y, w, h), color in fills:
        native[max(y - 1, 0) : y + h + 1, max(x - 1, 0) : x + w + 1] = color
    return native


def vignette(w: int, h: int, strength: float) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    return np.clip(1 - strength * d**2, 0, 1)[..., None]


VIGNETTE = vignette(480, 270, 0.55)


def brand(t: float) -> np.ndarray:
    yy, xx = np.mgrid[0:270, 0:480].astype(np.float32)
    cx = 240 + 30 * np.sin(t * 0.35)
    glow = np.exp(-(((xx - cx) / 210) ** 2 + ((yy + 40) / 150) ** 2))[..., None]
    wine = np.exp(-(((xx - 440) / 200) ** 2 + ((yy - 250) / 120) ** 2))[..., None]
    base = np.array(INK, np.float32) + glow * np.array([60, 44, 18], np.float32) + wine * (WINE - INK) * 1.4
    img = Image.fromarray(np.clip(base * VIGNETTE + 0 * xx[..., None], 0, 255).astype(np.uint8))
    return np.asarray(img.resize((W, H), Image.BILINEAR)).copy()


def backdrop(native: np.ndarray, progress: float, darkness: float) -> np.ndarray:
    h, w = native.shape[:2]
    band = native[(h - w * 9 // 16) // 2 :][: w * 9 // 16] if w * 9 // 16 <= h else native
    small = Image.fromarray(band).resize((160, 90), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))
    zoom = 1.10 + 0.06 * progress
    cw, ch = 160 / zoom, 90 / zoom
    box = ((160 - cw) / 2, (90 - ch) / 2, (160 + cw) / 2, (90 + ch) / 2)
    low = np.asarray(small.resize((480, 270), Image.BILINEAR, box=box), np.float32)
    warm = low * darkness * np.array([1.0, 0.86, 0.80], np.float32) + WINE * 0.35
    low = np.clip(warm * VIGNETTE, 0, 255).astype(np.uint8)
    return np.asarray(Image.fromarray(low).resize((W, H), Image.BILINEAR)).copy()


def place(canvas: np.ndarray, native: np.ndarray, scale: int, x: int, y: int, flash: float) -> None:
    big = np.repeat(np.repeat(native, scale, 0), scale, 1)
    if flash > 0:
        big = (big + (255 - big.astype(np.float32)) * flash).astype(np.uint8)
    h, w = big.shape[:2]
    shadow = canvas[y + 10 : y + h + 22, x - 6 : x + w + 6].astype(np.float32) * 0.45
    canvas[y + 10 : y + h + 22, x - 6 : x + w + 6] = shadow.astype(np.uint8)
    canvas[y : y + h, x : x + w] = big
    edge = np.array(BRASS, np.float32)
    for sl in [
        (slice(y - 3, y - 1), slice(x - 3, x + w + 3)),
        (slice(y + h + 1, y + h + 3), slice(x - 3, x + w + 3)),
        (slice(y - 3, y + h + 3), slice(x - 3, x - 1)),
        (slice(y - 3, y + h + 3), slice(x + w + 1, x + w + 3)),
    ]:
        canvas[sl] = (canvas[sl] * 0.45 + edge * 0.55).astype(np.uint8)


def draw_cues(canvas: Image.Image, cues: list[Cue], t: float) -> None:
    for cue in cues:
        alpha, dy = cue_state(cue, t)
        stamp(canvas, cue.text, cue.font, cue.size, cue.color, cue.x, cue.y + dy, cue.anchor, alpha)


def stopwatch(seconds: float) -> str:
    hundredths = int(seconds * 100 + 1e-6)
    return f"{hundredths // 6000}:{hundredths % 6000 // 100:02d}.{hundredths % 100:02d}"


def hud(canvas: Image.Image, shot: Shot, elapsed: float, after_kill: float) -> None:
    if shot.clock == "none":
        return
    name_y, clock_y, label_y = HUD_TOP if shot.kind in STAGED else HUD_BOTTOM
    stamp(canvas, TITLE[shot.slug].upper(), "Silkscreen", 32, BRASS, HUD_X, name_y, "ls", 1.0)
    if shot.clock == "record":
        stamp(canvas, stopwatch(shot.record), "Silkscreen", 56, IVORY, HUD_X, clock_y, "ls", 1.0)
        stamp(canvas, shot.label, "Silkscreen", 24, MUTED, HUD_X, label_y, "ls", 1.0)
        return
    if shot.clock == "finish" and after_kill >= 0:
        stamp(canvas, stopwatch(shot.record), "Silkscreen", 56, GREEN, HUD_X, clock_y, "ls", 1.0)
        stamp(canvas, shot.label, "Silkscreen", 24, GREEN, HUD_X, label_y, "ls", 1.0)
        pop = ease(after_kill / 0.35)
        rise = (1 - pop) * 20
        delta = stopwatch(PREVIOUS[shot.slug] - RECORD[shot.slug]).lstrip("0:")
        right = W - HUD_X
        stamp(canvas, "NEW RECORD", "Silkscreen", 24, BRASS, right, name_y + rise, "rs", pop)
        stamp(canvas, f"-{delta}", "Silkscreen", 56, GREEN, right, clock_y + rise, "rs", pop)
        stamp(canvas, "SECONDS", "Silkscreen", 24, GREEN, right, label_y + rise, "rs", pop)
        return
    stamp(canvas, stopwatch(elapsed), "Silkscreen", 56, IVORY, HUD_X, clock_y, "ls", 1.0)


def game_frames(shot: Shot, count: int):
    path = shot.video
    if shot.clock == "finish":
        total = round(duration_of(path) * FPS)
        before = frame(shot.kill) - frame(shot.start)
        start_index = total - before
        frames = reader(path, start_index / FPS, before, (256, 240), True)
        last = None
        for i in range(count):
            if i < before:
                last = next(frames)
            yield last, (start_index + i + 1) / FPS, (i - before + 1) / FPS
        return
    start_index = round(shot.src * FPS)
    for i, native in enumerate(reader(path, shot.src, count, (256, 240), True)):
        offset = 1
        yield native, (start_index + i + offset) / FPS, -1.0


def render_game(shot: Shot, count: int, first: int):
    fills = None
    for i, (native, elapsed, after_kill) in enumerate(game_frames(shot, count)):
        t = (first + i) / FPS
        if fills is None:
            fills = mask_fills(shot.slug, native)
        native = masked(native.copy(), fills)
        if shot.clock == "finish" and after_kill > -0.5 and shot.slug in FINISH_MASKS:
            native = masked(native, mask_fills_boxes(FINISH_MASKS[shot.slug], native))
        canvas = backdrop(native, i / max(count - 1, 1), 0.42)
        flash = 0.5 * max(0.0, 1 - after_kill / 0.15) if after_kill >= 0 else 0.0
        if after_kill > 0.15:
            native = (native.astype(np.float32) * (1 - 0.3 * ease((after_kill - 0.15) / 0.8))).astype(np.uint8)
        if shot.kind in STAGED:
            place(canvas, native, 3, STAGE_X, STAGE_Y, flash)
        elif shot.kind == "side":
            place(canvas, native, 3, SIDE_X, SIDE_Y, flash)
        else:
            place(canvas, native, 4, 448, 60, flash)
        img = Image.fromarray(canvas).convert("RGBA")
        hud(img, shot, elapsed, after_kill)
        draw_cues(img, shot.cues, t)
        yield img


def render_stream(shot: Shot, count: int, first: int):
    fills = None
    for i, native in enumerate(reader(source(shot.slug), shot.src, count, (416, 240), False)):
        t = (first + i) / FPS
        if fills is None:
            fills = mask_fills(shot.slug, native[:, :256])
        native = masked(native.copy(), fills)
        canvas = backdrop(native[:, :256], i / max(count - 1, 1), 0.3)
        dim = (native.astype(np.float32) * 0.42).astype(np.uint8)
        place(canvas, dim, 3, (W - 3 * 416) // 2, STAGE_Y, 0)
        img = Image.fromarray(canvas).convert("RGBA")
        draw_cues(img, shot.cues, t)
        yield img


def wall_streams(count: int):
    streams = []
    for slug in WALL_ORDER:
        path = source(slug)
        start = WALL_FROM[slug] if slug in WALL_FROM else duration_of(path) * 0.45
        streams.append((slug, reader(path, start, count, (256, 240), True)))
    return streams


def wall_canvases(count: int, first: int, lift_from: float):
    streams = wall_streams(count)
    fills = {}
    for i in range(count):
        t = (first + i) / FPS
        canvas = brand(t)
        lift = ease((t - lift_from) / 0.5)
        for k, (slug, s) in enumerate(streams):
            native = next(s)
            if slug not in fills:
                fills[slug] = mask_fills(slug, native)
            native = masked(native.copy(), fills[slug])
            x, y = WALL_X + (k % WALL_COLUMNS) * 264, WALL_Y + (k // WALL_COLUMNS) * 248
            canvas[y : y + 240, x : x + 256] = (native.astype(np.float32) * (0.30 + 0.25 * (1 - lift))).astype(np.uint8)
        yield canvas


def render_wall(shot: Shot, count: int, first: int):
    for i, canvas in enumerate(wall_canvases(count, first, shot.start)):
        t = (first + i) / FPS
        img = Image.fromarray(canvas).convert("RGBA")
        if shot.lyrics == "chorus":
            reveal_lockup(img, CHORUS_LOCKUP, CHORUS_TOP, t, shot.start, last_call(t))
        draw_cues(img, shot.cues, t)
        yield img


def sequence_canvases(start: float, stop: float, count: int):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.4f}", "-t", f"{stop - start:.4f}", "-i", str(SEQUENCE),
           "-vf", f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}",
           "-frames:v", str(count), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]  # fmt: skip
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    last = None
    for _ in range(count):
        data = proc.stdout.read(W * H * 3)
        if len(data) == W * H * 3:
            last = np.frombuffer(data, np.uint8).reshape(H, W, 3).astype(np.float32)
        if last is None:
            raise RuntimeError(f"no frames from {SEQUENCE} at {start}")
        yield last * SEQUENCE_GRADE + WINE * 0.2
    proc.stdout.close()
    proc.wait()


def record_pop(img: Image.Image, records: list[tuple[str, float]], t: float, end: float) -> None:
    for (slug, kill), until in zip(records, [kill for _, kill in records[1:]] + [end]):
        if kill <= t < until:
            hud(img, Shot("stage", kill, until, slug, clock="finish", kill=kill), 0.0, t - kill)


def render_sequence(shot: Shot, count: int, first: int):
    for i, canvas in enumerate(sequence_canvases(shot.src, shot.kill, count)):
        t = (first + i) / FPS
        img = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).convert("RGBA")
        reveal_lockup(img, CHORUS_LOCKUP, CHORUS_TOP, t, shot.start, last_call(t))
        record_pop(img, shot.records, t, shot.end)
        yield img


def render_black(shot: Shot, count: int, first: int):
    for i in range(count):
        t = (first + i) / FPS
        img = Image.fromarray(brand(t) if shot.cues else np.zeros((H, W, 3), np.uint8)).convert("RGBA")
        draw_cues(img, shot.cues, t)
        yield img


@cache
def emblem(size: int) -> Image.Image:
    return Image.open(LOGO).convert("RGBA").resize((size, size), Image.LANCZOS)


@cache
def halo(size: int) -> Image.Image:
    pad = size // 4
    alpha = Image.new("L", (size + 2 * pad, size + 2 * pad), 0)
    alpha.paste(emblem(size).getchannel("A"), (pad, pad))
    glow = Image.new("RGBA", alpha.size, MINT + (0,))
    glow.putalpha(alpha.filter(ImageFilter.GaussianBlur(size // 10)))
    return glow


def reveal(canvas: Image.Image, size: int, top: int, t: float, t_in: float, pulse_at: float) -> None:
    if t < t_in:
        return
    grow = ease((t - t_in) / 0.7)
    pulse = max(0.0, 1 - (t - pulse_at) / 0.9) if t >= pulse_at else 0.0
    glow = halo(size)
    canvas.alpha_composite(
        faded(glow, 0.35 * grow + 0.6 * pulse), (960 - glow.width // 2, top + size // 2 - glow.height // 2)
    )
    scaled = round(size * (0.94 + 0.06 * grow))
    logo = faded(emblem(scaled), grow)
    canvas.alpha_composite(logo, (960 - scaled // 2, top + (size - scaled) // 2))


@cache
def lockup(width: int) -> Image.Image:
    img = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=LOCKUP, width=width)))).convert("RGBA")
    return img.crop(img.getchannel("A").getbbox())


@cache
def lockup_halo(width: int) -> Image.Image:
    mark = lockup(width)
    pad = width // 8
    alpha = Image.new("L", (mark.width + 2 * pad, mark.height + 2 * pad), 0)
    alpha.paste(mark.getchannel("A"), (pad, pad))
    glow = Image.new("RGBA", alpha.size, BRASS + (0,))
    glow.putalpha(alpha.filter(ImageFilter.GaussianBlur(width // 40)))
    return glow


def reveal_lockup(canvas: Image.Image, width: int, top: int, t: float, t_in: float, pulse_at: float) -> None:
    if t < t_in:
        return
    grow = ease((t - t_in) / 0.6)
    pulse = max(0.0, 1 - (t - pulse_at) / 0.9) if t >= pulse_at else 0.0
    full = lockup(width)
    if pulse > 0:
        glow = lockup_halo(width)
        canvas.alpha_composite(
            faded(glow, 0.7 * pulse), (960 - glow.width // 2, top + full.height // 2 - glow.height // 2)
        )
    mark = faded(lockup(round(width * (0.96 + 0.04 * grow))), grow)
    canvas.alpha_composite(
        mark, (960 - mark.width // 2, top + (full.height - mark.height) // 2 + round((1 - grow) * 14))
    )


def render_title(shot: Shot, count: int, first: int):
    lockup_top = TITLE_TOP + TITLE_EMBLEM + 60
    for i in range(count):
        t = (first + i) / FPS
        img = Image.fromarray(brand(t)).convert("RGBA")
        reveal(img, TITLE_EMBLEM, TITLE_TOP, t, shot.start, bar(8))
        reveal_lockup(img, TITLE_LOCKUP, lockup_top, t, bar(7.5), bar(8))
        yield img


def render_end(shot: Shot, count: int, first: int):
    rule_in = bar(95) + 0.5
    for i in range(count):
        t = (first + i) / FPS
        img = Image.fromarray(brand(t)).convert("RGBA")
        hit = max(0.0, 1 - (t - FINAL_HIT) / 0.9) if t >= FINAL_HIT else 0.0
        reveal_lockup(img, END_LOCKUP, END_TOP, t, shot.start, FINAL_HIT)
        draw_cues(img, shot.cues, t)
        width = int(560 * ease((t - rule_in) / 0.6))
        if width > 0:
            draw = ImageDraw.Draw(img)
            shade = tuple(int(c + (255 - c) * hit * 0.6) for c in BRASS)
            draw.rectangle((960 - width // 2, 612, 960 + width // 2, 614), fill=shade + (255,))
        yield img


def render_credit(shot: Shot, count: int, first: int):
    mark = Image.open(COMPANY_LOGO).convert("RGBA")
    for i in range(count):
        t = (first + i) / FPS
        img = Image.fromarray(brand(t)).convert("RGBA")
        stamp(img, "Brought to you by", DISPLAY, 56, MUTED, 960, CREDIT_TOP - 70, "mm", ease((t - shot.start) / 0.5))
        grow = ease((t - shot.start - 0.25) / 0.7)
        img.alpha_composite(faded(mark, grow), (960 - mark.width // 2, CREDIT_TOP + round((1 - grow) * 14)))
        fade = min(1.0, (END - t) / 0.9)
        if fade < 1:
            arr = np.asarray(img.convert("RGB"), np.float32) * max(fade, 0)
            img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
        yield img


RENDERERS = {
    "game": render_game, "side": render_game, "stage": render_game, "power": render_game, "stream": render_stream,
    "wall": render_wall, "black": render_black, "end": render_end, "title": render_title, "credit": render_credit,
    "sequence": render_sequence,
}  # fmt: skip


def frames(only: set[int] | None):
    for shot in shots():
        first, last = frame(shot.start), frame(shot.end)
        count = last - first
        if only is not None and not any(first <= f < last for f in only):
            continue
        for i, img in enumerate(RENDERERS[shot.kind](shot, count, first)):
            if shot.lyrics:
                draw_lyrics(img, shot.lyrics, (first + i) / FPS)
            if shot.kind == "power":
                img = powered(img, i / FPS)
            yield first + i, img


def encode(target: Path, stills: dict[int, str]) -> None:
    cmd = [
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-x264-params", "keyint=120:min-keyint=60", str(target),
    ]  # fmt: skip
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    expected = 0
    for index, img in frames(None):
        if index != expected:
            raise RuntimeError(f"frame gap at {index}, expected {expected}")
        expected += 1
        rgb = img.convert("RGB")
        if index in stills:
            rgb.save(OUT / stills[index])
        proc.stdin.write(rgb.tobytes())
        if index % 600 == 0:
            print("frame", index, flush=True)
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("encode failed")
    print("frames", expected)


def preview(times: list[float]) -> None:
    wanted = {frame(t): t for t in times}
    for index, img in frames(set(wanted)):
        if index in wanted:
            img.convert("RGB").save(OUT / f"preview_{wanted[index]:06.2f}.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    if sys.argv[1] == "preview":
        preview([float(v) for v in sys.argv[2:]])
    else:
        stills = {frame(float(t)): name for t, name in (arg.split("=") for arg in sys.argv[2:])}
        encode(OUT / "video.mp4", stills)

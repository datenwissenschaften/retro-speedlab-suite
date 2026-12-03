from functools import cache

import numpy as np
from edl import BRASS, DISPLAY, IVORY, LYRICS, Cue, Lyric
from PIL import Image, ImageDraw
from text import H, W, cue_state, ease, faded, font, sprite, stamp

LYRIC_LAYOUT = {"bottom": (960, 950, "m", 1760, 92), "chorus": (960, 900, "m", 1700, 104)}
POWER_LINE = 0.10
POWER_OPEN = 0.30
POWER_SETTLE = 1.6


def fitted(text: str, size: int, width: int) -> int:
    while font(DISPLAY, size).getlength(text) > width:
        size -= 2
    return size


def wrapped(text: str, size: int, width: int) -> list[tuple[str, int]]:
    if fitted(text, size, width) >= size * 0.8:
        return [(text, fitted(text, size, width))]
    if ", " in text:
        head, tail = text.split(", ", 1)
        head += ","
    else:
        words = text.split()
        cut = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(text) / 2))
        head, tail = " ".join(words[:cut]), " ".join(words[cut:])
    return [(head, fitted(head, size, width)), (tail, fitted(tail, size, width))]


@cache
def bare(text: str, size: int, color: tuple) -> Image.Image:
    img, ox, oy = sprite(text, DISPLAY, size, color, None)
    plain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(plain).text((ox, oy), text, font=font(DISPLAY, size), fill=color + (255,), anchor="ls")
    return plain


def row_layout(
    rows: list[tuple[str, int]], x: float, y: float, align: str
) -> list[tuple[str, int, float, float, list[tuple[float, float]]]]:
    step = min(size for _, size in rows) * 1.25
    laid = []
    for k, (text, size) in enumerate(rows):
        f = font(DISPLAY, size)
        left = x if align == "l" else x - f.getlength(text) / 2
        spans, cursor = [], 0.0
        for word in text.split():
            spans.append((left + cursor, left + cursor + f.getlength(word)))
            cursor += f.getlength(word + " ")
        laid.append((text, size, left, y - step * (len(rows) - 1) / 2 + k * step, spans))
    return laid


def sung_until(spans: list[tuple[float, float]], words: list[tuple[float, float]], t: float) -> float:
    edge = spans[0][0]
    for (x0, x1), (start, end) in zip(spans, words):
        if t >= end:
            edge = x1
        elif t >= start:
            edge = x0 + (x1 - x0) * (t - start) / (end - start)
    return edge


def draw_row(canvas: Image.Image, text: str, size: int, left: float, row_y: float, edge: float, alpha: float) -> None:
    stamp(canvas, text, DISPLAY, size, IVORY, left, row_y, "lm", alpha)
    if edge <= left:
        return
    _, top, _, bottom = font(DISPLAY, size).getbbox(text, anchor="ls")
    _, ox, oy = sprite(text, DISPLAY, size, IVORY, None)
    corner = (round(left - ox), round(row_y - (top + bottom) / 2 - oy))
    sung = faded(bare(text, size, BRASS), alpha)
    canvas.alpha_composite(sung.crop((0, 0, max(1, round(edge - corner[0])), sung.height)), corner)


def draw_karaoke(canvas: Image.Image, lyric: Lyric, layout: str, t: float) -> None:
    x, y, align, width, size = LYRIC_LAYOUT[layout]
    alpha, dy = cue_state(Cue(lyric.text, DISPLAY, size, IVORY, x, y, lyric.t_in, lyric.t_out), t)
    if alpha <= 0:
        return
    timing = iter(lyric.words)
    for text, row_size, left, row_y, spans in row_layout(wrapped(lyric.text, size, width), x, y + dy, align):
        row_words = [next(timing) for _ in spans]
        draw_row(canvas, text, row_size, left, row_y, sung_until(spans, row_words, t), alpha)


def draw_lyrics(canvas: Image.Image, layout: str, t: float) -> None:
    for lyric in LYRICS:
        if lyric.t_in <= t < lyric.t_out:
            draw_karaoke(canvas, lyric, layout, t)


def last_call(t: float) -> float:
    calls = [lyric.words[0][0] for lyric in LYRICS if lyric.text.startswith("RetroSpeedLab") and lyric.words[0][0] <= t]
    return calls[-1] if calls else -10.0


def powered(img: Image.Image, since: float) -> Image.Image:
    if since >= POWER_SETTLE:
        return img
    out = np.zeros((H, W, 3), np.float32)
    if since < POWER_LINE:
        half_w = max(2, int(W / 2 * ease(since / POWER_LINE)))
        out[H // 2 - 3 : H // 2 + 3, W // 2 - half_w : W // 2 + half_w] = 255
        return Image.fromarray(out.astype(np.uint8)).convert("RGBA")
    band = max(6, int(H * ease((since - POWER_LINE) / POWER_OPEN)))
    squeezed = np.asarray(img.convert("RGB").resize((W, band), Image.BILINEAR), np.float32)
    flash = max(0.0, 1 - (since - POWER_LINE) / 0.5)
    top = (H - band) // 2
    out[top : top + band] = squeezed + (255 - squeezed) * flash * 0.85
    scanlines = 1 - 0.35 * (1 - ease(since / POWER_SETTLE)) * (np.arange(H) % 4 < 2)
    out *= scanlines[:, None, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")

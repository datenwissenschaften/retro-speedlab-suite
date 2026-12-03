from functools import cache
from pathlib import Path

from edl import Cue
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
FONTS = Path(__file__).resolve().parents[3] / "src" / "retrospeedlab" / "backend" / "promotion" / "fonts"
FONT_FILES = {"Limelight": FONTS / "Limelight-Regular.ttf", "Silkscreen": FONTS / "Silkscreen-Bold.ttf"}
INK = (18, 15, 18)
MINT = (97, 231, 207)


@cache
def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_FILES[name]), size)


@cache
def sprite(text: str, family: str, size: int, color: tuple, glow: tuple | None) -> tuple[Image.Image, int, int]:
    f = font(family, size)
    left, top, right, bottom = f.getbbox(text, anchor="ls")
    pad = size // 2 + 16
    img = Image.new("RGBA", (right - left + 2 * pad, bottom - top + 2 * pad), (0, 0, 0, 0))
    ox, oy = pad - left, pad - top
    shade = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shade).text((ox, oy), text, font=f, fill=INK + (235,), anchor="ls")
    shade = shade.filter(ImageFilter.GaussianBlur(max(size // 10, 4)))
    img = Image.alpha_composite(img, shade)
    if glow:
        halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(halo).text((ox, oy), text, font=f, fill=glow, anchor="ls")
        img = Image.alpha_composite(img, halo.filter(ImageFilter.GaussianBlur(size // 6)))
    ImageDraw.Draw(img).text((ox, oy), text, font=f, fill=color + (255,), anchor="ls")
    return img, ox, oy


def stamp(canvas: Image.Image, text: str, family: str, size: int, color: tuple, x: float, y: float,
          anchor: str, alpha: float, glow: tuple | None = None) -> None:  # fmt: skip
    if alpha <= 0:
        return
    img, ox, oy = sprite(text, family, size, color, glow)
    left, top, right, bottom = font(family, size).getbbox(text, anchor="ls")
    x -= {"l": 0, "m": (left + right) / 2, "r": right}[anchor[0]]
    y -= (top + bottom) / 2 if anchor[1] == "m" else 0
    if alpha < 1:
        a = img.getchannel("A").point(lambda v: int(v * alpha))
        img = img.copy()
        img.putalpha(a)
    canvas.alpha_composite(img, (int(round(x - ox)), int(round(y - oy))))


def ease(v: float) -> float:
    v = min(max(v, 0.0), 1.0)
    return 1 - (1 - v) ** 3


def cue_state(cue: Cue, t: float) -> tuple[float, float]:
    if t < cue.t_in or t >= cue.t_out:
        return 0.0, 0.0
    rise = ease((t - cue.t_in) / 0.45)
    fall = min(1.0, (cue.t_out - t) / 0.16)
    return rise * fall, (1 - rise) * 26


def faded(img: Image.Image, alpha: float) -> Image.Image:
    if alpha >= 1:
        return img
    out = img.copy()
    out.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    return out

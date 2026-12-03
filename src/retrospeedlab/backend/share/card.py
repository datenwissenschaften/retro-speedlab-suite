from dataclasses import astuple, dataclass
from functools import cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ..promotion.short.render import FONTS

WIDTH = 1200
HEIGHT = 630
INK = "#120f12"
VELVET = "#1d171c"
BRASS = "#e6b85c"
COPPER_DARK = "#63351f"
MINT = "#61e7cf"
IVORY = "#fff8e8"
MUTED = "#c8bda9"
PIXEL = FONTS / "Silkscreen-Bold.ttf"
DISPLAY = FONTS / "Limelight-Regular.ttf"
COVER_SIZE = (512, 480)
COVER_AT = (48, 75)
FRAME = 6
SHADOW = 10
TEXT_LEFT = 616
TEXT_WIDTH = WIDTH - TEXT_LEFT - 40
ELLIPSIS = "..."


@dataclass(frozen=True, slots=True)
class Card:
    kicker: str
    title: str
    name: str
    time: str
    verdict: str
    detail: str
    footer: str
    site: str


@dataclass(frozen=True, slots=True)
class Row:
    font: Path
    sizes: tuple[int, ...]
    color: str
    top: int


ROWS = (
    Row(PIXEL, (24, 16), MINT, 78),
    Row(DISPLAY, (64, 56, 48, 40), IVORY, 112),
    Row(PIXEL, (40, 32, 24), BRASS, 214),
    Row(PIXEL, (96, 80, 64), IVORY, 262),
    Row(PIXEL, (32, 24, 16), MINT, 392),
    Row(PIXEL, (24, 16), MUTED, 442),
    Row(PIXEL, (16,), MUTED, 512),
    Row(PIXEL, (24,), BRASS, 540),
)


@cache
def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def fitted(text: str, row: Row) -> tuple[str, ImageFont.FreeTypeFont]:
    for size in row.sizes:
        if font(row.font, size).getlength(text) <= TEXT_WIDTH:
            return text, font(row.font, size)
    smallest = font(row.font, row.sizes[-1])
    while smallest.getlength(text + ELLIPSIS) > TEXT_WIDTH:
        text = text[:-1]
    return text + ELLIPSIS, smallest


def framed_cover(image: Image.Image, cover: bytes) -> None:
    left, top = COVER_AT
    right, bottom = left + COVER_SIZE[0], top + COVER_SIZE[1]
    draw = ImageDraw.Draw(image)
    draw.rectangle((left + SHADOW, top + SHADOW, right + SHADOW + FRAME, bottom + SHADOW + FRAME), fill=COPPER_DARK)
    draw.rectangle((left - FRAME, top - FRAME, right + FRAME - 1, bottom + FRAME - 1), fill=BRASS)
    picture = Image.open(BytesIO(cover)).convert("RGB").resize(COVER_SIZE, Image.Resampling.NEAREST)
    image.paste(picture, COVER_AT)


def card_png(card: Card, cover: bytes) -> bytes:
    image = Image.new("RGB", (WIDTH, HEIGHT), INK)
    draw = ImageDraw.Draw(image)
    draw.rectangle((TEXT_LEFT - 24, 48, WIDTH - 24, HEIGHT - 48), fill=VELVET)
    framed_cover(image, cover)
    for text, row in zip(astuple(card), ROWS, strict=True):
        shown, chosen = fitted(text, row)
        draw.text((TEXT_LEFT, row.top), shown, font=chosen, fill=row.color)
    png = BytesIO()
    image.save(png, format="PNG", optimize=True)
    return png.getvalue()

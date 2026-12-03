import re
from pathlib import Path

import resvg_py

FONTS = Path(__file__).with_name("fonts")
WIDTH = 1200
HEIGHT = 675
TEXT_FONT = "Josefin Sans"
FALLBACK = "sans-serif"
FAMILY = re.compile(r"font-family\s*[=:]\s*(\"[^\"]*\"|'[^']*'|[^;\"'>]+)")


def png_name(figure: str) -> str:
    return Path(figure).with_suffix(".png").name


def rendered(svg: str) -> bytes:
    if unfallen := [family for family in FAMILY.findall(svg) if FALLBACK not in family]:
        raise ValueError(f"A figure names fonts without the {FALLBACK} fallback, so its text would vanish: {unfallen}")
    return resvg_py.svg_to_bytes(
        svg_string=svg,
        skip_system_fonts=True,
        font_dirs=[str(FONTS)],
        font_family=TEXT_FONT,
        sans_serif_family=TEXT_FONT,
        width=WIDTH,
        height=HEIGHT,
    )

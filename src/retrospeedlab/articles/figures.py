import re
from pathlib import Path

import resvg_py

FONTS = Path(__file__).with_name("fonts")
WIDTH = 1200
HEIGHT = 675
TEXT_FONT = "Josefin Sans"
FALLBACK = "sans-serif"
# the families resvg draws without system fonts: the bundled ones and the fallback mapped to Josefin Sans
DRAWN = {TEXT_FONT, "Silkscreen", FALLBACK}
# an attribute's whole value, or a CSS declaration up to its end, quoted names included
FAMILY = re.compile(r"font-family\s*(?:=\s*(?:\"([^\"]*)\"|'([^']*)')|:\s*((?:\"[^\"]*\"|'[^']*'|[^;}<\"'])+))")


def png_name(figure: str) -> str:
    return Path(figure).with_suffix(".png").name


def drawn(family: str) -> set[str]:
    return {name.strip().strip("'\"") for name in family.split(",")}


def rendered(svg: str) -> bytes:
    families = ["".join(found).strip() for found in FAMILY.findall(svg)]
    if unfallen := [family for family in families if DRAWN.isdisjoint(drawn(family))]:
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

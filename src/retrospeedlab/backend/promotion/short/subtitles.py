import re

from .layout import CLOCK_BASELINE, END_CARD_BOTTOM, HEIGHT, LEFT, RIGHT, SITE_TOP, TEXT_TOP, TITLE_TOP, WIDTH
from .timeline import CAPTION, DELTA, END_CARD, HOOK, SPOTLIGHT, TITLE, Cue

WORD_MILLISECONDS = 110
FADE_MILLISECONDS = 90
GLINT_MILLISECONDS = 220
CENTISECONDS = 100
SECONDS_PER_HOUR = 3600
SECONDS_PER_MINUTE = 60
STYLE_FIELDS = (
    "Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
    "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
    "MarginL, MarginR, MarginV, Encoding"
)
IVORY = "E8F8FF"
BRASS = "5CB8E6"
MINT = "CFE761"
GREEN = "84DC3D"
INK = "&H00120F12"
SHADE = "&H80120F12"
TOP_LEFT = 7
BOTTOM_RIGHT = 3
BOTTOM_CENTER = 2
STYLES = (
    f"Title,Silkscreen,40,&H00{MINT},&H00{MINT},{INK},{SHADE},-1,0,0,0,100,100,3,0,1,3,2,{TOP_LEFT},"
    f"{LEFT},{RIGHT},{TITLE_TOP}",
    f"Hook,Silkscreen,64,&H00{BRASS},&H00{BRASS},{INK},{SHADE},-1,0,0,0,100,100,0,0,1,6,3,{TOP_LEFT},"
    f"{LEFT},{RIGHT},{TEXT_TOP}",
    f"Caption,Silkscreen,52,&H00{IVORY},&H00{IVORY},{INK},{SHADE},-1,0,0,0,100,100,0,0,1,5,3,{TOP_LEFT},"
    f"{LEFT},{RIGHT},{TEXT_TOP}",
    f"Site,Silkscreen,30,&H00{IVORY},&H00{IVORY},{INK},{SHADE},-1,0,0,0,100,100,2,0,1,3,2,{TOP_LEFT},"
    f"{LEFT},{RIGHT},{SITE_TOP}",
    f"Spotlight,Silkscreen,40,&H00{BRASS},&H00{BRASS},{INK},{SHADE},-1,0,0,0,100,100,2,0,1,4,2,{TOP_LEFT},"
    f"{LEFT},{RIGHT},{SITE_TOP}",
    f"Delta,Silkscreen,58,&H00{GREEN},&H00{GREEN},{INK},{SHADE},-1,0,0,0,100,100,0,0,1,5,3,{BOTTOM_RIGHT},"
    f"0,{RIGHT},{HEIGHT - CLOCK_BASELINE}",
    f"EndCard,Silkscreen,60,&H00{BRASS},&H00{BRASS},{INK},{SHADE},-1,0,0,0,100,100,2,0,1,6,3,{BOTTOM_CENTER},"
    f"{LEFT},{LEFT},{END_CARD_BOTTOM}",
)
POP = r"{\fscx86\fscy86\t(0,160,\fscx100\fscy100)}"
SLAM = r"{\fscx180\fscy180\t(0,200,\fscx100\fscy100)}"
PLAYER_TAG = rf" / {{\1c&H{IVORY}&}}AI SPEEDRUN"
UNIT = re.compile(r"(\d) S\b")
HARD_SPACE = r"\1\\hS"


def stamp(seconds: float) -> str:
    centiseconds = round(seconds * CENTISECONDS)
    whole, hundredths = divmod(centiseconds, CENTISECONDS)
    hours, rest = divmod(whole, SECONDS_PER_HOUR)
    minutes, secs = divmod(rest, SECONDS_PER_MINUTE)
    return f"{hours}:{minutes:02d}:{secs:02d}.{hundredths:02d}"


def appearing(text: str) -> str:
    words = []
    for index, word in enumerate(text.split()):
        shown = index * WORD_MILLISECONDS
        words.append(rf"{{\alpha&HFF&\t({shown},{shown + FADE_MILLISECONDS},\alpha&H00&)}}{word}")
    return " ".join(words)


def snapping(text: str) -> str:
    words = []
    for index, word in enumerate(text.split()):
        shown = index * WORD_MILLISECONDS
        glint = rf"\t({shown},{shown + GLINT_MILLISECONDS},\1c&H{BRASS}&)"
        words.append(rf"{{\alpha&HFF&\1c&H{IVORY}&\t({shown},{shown + 1},\alpha&H00&){glint}}}{word}")
    return " ".join(words)


def animated(cue: Cue) -> str:
    text = UNIT.sub(HARD_SPACE, cue.text.upper())
    if cue.style == HOOK:
        return POP + snapping(text)
    if cue.style == CAPTION:
        return POP + appearing(text)
    if cue.style in (DELTA, SPOTLIGHT, END_CARD):
        return SLAM + text
    if cue.style == TITLE:
        return text + PLAYER_TAG
    return text


def dialogue(cue: Cue) -> str:
    return f"Dialogue: 0,{stamp(cue.start)},{stamp(cue.end)},{cue.style},,0,0,0,,{animated(cue)}"


def subtitles(cues: list[Cue]) -> str:
    return "\n".join(
        [
            "[Script Info]",
            "ScriptType: v4.00+",
            f"PlayResX: {WIDTH}",
            f"PlayResY: {HEIGHT}",
            "WrapStyle: 0",
            "ScaledBorderAndShadow: yes",
            "",
            "[V4+ Styles]",
            f"Format: {STYLE_FIELDS}",
            *(f"Style: {style}" for style in STYLES),
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
            *(dialogue(cue) for cue in cues),
            "",
        ]
    )

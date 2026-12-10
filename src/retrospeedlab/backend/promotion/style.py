import re

from ..narration.line import NUMBER, refuse

BANNED_PHRASES = (
    "delve",
    "unleash",
    "game-changer",
    "game changer",
    "ever-evolving",
    "in the world of",
    "let's dive in",
    "dive into",
    "buckle up",
    "embark",
    "journey",
    "testament to",
    "revolutionize",
    "cutting-edge",
    "seamless",
    "elevate",
    "harness the power",
    "unlock",
    "mind-blowing",
    "insane",
    "in today's",
    "as an ai",
)
FORBIDDEN_MARKS = ("#", "://", "{", "}", "\\", "!!", "?!", "\n")
ONE_AI = re.compile(
    r"\bown (?:[\w-]+ ){0,2}games?\b"
    r"|\bRetro ?Speed ?Lab,? (?:is )?an AI\b"
    r"|\bRetro AI\b"
    r"|\bspeedrun AI\b[^.?!,;]*?\b(?:design|creat|invent)"
    r"|\bdesign\w*\b[^.?!,;]*\band (?:then )?speedr[au]ns?\b",
    re.IGNORECASE,
)
MAX_EMOJI = 2
EMOJI_START = 0x1F000
SYMBOL_RANGE = range(0x2600, 0x27C0)

STYLE_GUIDE = f"""Style:
- Write like a human speedrun creator: short, punchy, specific. Lead with the concrete result.
- Vary how sentences start. Plain words, active voice, no filler.
- At most one or two emoji in a post, none in titles, hooks or captions. No exclamation chains.
- Never use these phrases: {", ".join(BANNED_PHRASES)}.
Truth:
- Use only the facts given. Never invent a number, time, count, name or claim.
- Copy every number exactly as the facts write it.
- Two separate AIs take part: an AI game designer made the games, the speedrun AI plays them. Never write that one AI \
does both, that the speedrun AI designs or creates games, that RetroSpeedLab is an AI, or "its own games".
- Never write "Retro AI".
- Describe only the original game named in the facts. Never name or compare with any other game.
- No hashtags, links, quotes or markdown; they are added for you."""


def emoji_count(text: str) -> int:
    return sum(ord(character) >= EMOJI_START or ord(character) in SYMBOL_RANGE for character in text)


def checked(text: str, facts: str, limit: int) -> str:
    line = text.strip()
    if not line:
        refuse("The draft is empty", text)
    if len(line) > limit:
        refuse(f"The draft is longer than {limit} characters", line)
    lowered = line.lower()
    marks = [mark for mark in FORBIDDEN_MARKS if mark in line]
    if marks:
        refuse(f"The draft holds {marks}", line)
    banned = [phrase for phrase in BANNED_PHRASES if phrase in lowered]
    if banned:
        refuse(f"The draft uses banned phrases {banned}", line)
    if ONE_AI.search(line):
        refuse("The draft lets the speedrun AI design games; an AI game designer made them", line)
    if emoji_count(line) > MAX_EMOJI:
        refuse(f"The draft holds more than {MAX_EMOJI} emoji", line)
    invented = set(NUMBER.findall(line)) - set(NUMBER.findall(facts))
    if invented:
        refuse("The draft holds numbers that are not in the facts", f"{sorted(invented)} in {line}")
    return line

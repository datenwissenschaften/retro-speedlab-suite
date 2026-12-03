import re

from ..narration.line import refuse, validated_line, writing_limit
from ..narration.openrouter import complete
from ..narration.retry import refusal_retry

HEADLINE_LIMIT = 80
LINE_LIMIT = 180
CARD_LINES = 3
LABEL = re.compile(r"^\s*(?:line \d+|headline)\s*:", re.IGNORECASE)
SYSTEM = """You write the card for one lab run on the website of an AI that speedruns {game}. When the search gets \
stuck, Claude Code works on the game's speedrun code in a lab run of up to 45 minutes and writes a report. Read the \
report and write exactly {count} lines.
Line 1: a headline of at most {headline} characters.
Lines 2 to {count}: one sentence each, at most {line} characters: what Claude found or changed, what it means for \
the run, and what comes next.
Rules:
- Use only facts from the report. Never invent anything; copy every number exactly as the report writes it.
- Never mention RAM addresses, hex numbers, file names, code identifiers, commits or tests.
- Professional, concise and precise. No jokes, no slang, no exclamation marks.
- Plain text only: no markdown, bullets, numbering, quotes, hashtags, links or emojis.
- Reply with the {count} lines only."""
SHORTEN = """Shorten the sentence to at most {limit} characters. Keep its meaning and copy every number exactly as it \
is written. Plain text only. Reply with the shortened sentence only."""
RESHAPE = """Rewrite the card as exactly {count} lines: a headline of at most {headline} characters, then {sentences} \
lines of one sentence each, at most {line} characters. Keep its meaning and copy every number exactly as it is \
written. Plain text only. Reply with the {count} lines only."""


def card_lines(written: str) -> list[str]:
    return [LABEL.sub("", line) for line in written.splitlines() if line.strip()]


async def card_line(openrouter: dict[str, str], line: str, report: str, limit: int) -> str:
    if len(line.strip()) > limit:
        line = await complete(openrouter, SHORTEN.format(limit=writing_limit(limit)), line)
    return validated_line(line, report, limit)


def card_system(game: str) -> str:
    return SYSTEM.format(
        game=game,
        count=CARD_LINES + 1,
        headline=writing_limit(HEADLINE_LIMIT),
        line=writing_limit(LINE_LIMIT),
    )


def reshape_system() -> str:
    return RESHAPE.format(
        count=CARD_LINES + 1,
        headline=writing_limit(HEADLINE_LIMIT),
        sentences=CARD_LINES,
        line=writing_limit(LINE_LIMIT),
    )


@refusal_retry
async def write_card(openrouter: dict[str, str], game: str, report: str) -> tuple[str, list[str]]:
    written = await complete(openrouter, card_system(game), report)
    lines = card_lines(written)
    if len(lines) != CARD_LINES + 1:
        written = await complete(openrouter, reshape_system(), written)
        lines = card_lines(written)
    if len(lines) != CARD_LINES + 1:
        refuse(f"The model did not write {CARD_LINES + 1} lines", written)
    headline = await card_line(openrouter, lines[0], report, HEADLINE_LIMIT)
    return headline, [await card_line(openrouter, line, report, LINE_LIMIT) for line in lines[1:]]

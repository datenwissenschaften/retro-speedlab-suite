import re

from ..discord.writer import Check
from ..narration.line import refuse, validated_line, writing_limit
from ..promotion.style import emoji_count
from .learner import BULLETS, EMOJI, PLAIN, STORY, Variant
from .sections import BEST, CLOSER, HUMANS, LAB, LEVEL, RIVALRY, RUN, Section

BRAND = "RetroSpeedLab"
TITLE = f"Today at {BRAND}"
CALENDAR = "📅"
BULLET = "•"
LIST_MARKS = "•-*· "
EMOJIS = {LEVEL: "🏆", BEST: "⚡", RUN: "⏱️", CLOSER: "📍", LAB: "🧪", HUMANS: "🎮", RIVALRY: "🤖"}
LINE_LIMIT = 160
STORY_LIMIT = 400
BRAND_SPELLINGS = re.compile(r"retro\W*speed\W*lab", re.IGNORECASE)
SYSTEM = f"""You write the daily recap for the {BRAND} Discord server. {BRAND} is a game studio run by AI agents: \
an AI game designer made original 8-bit games, a speedrun AI races them live on Twitch, Claude Code improves the \
speedrun AI in lab runs, and people race the AI on the games site.
Read the day's facts and write the recap for the community: friendly, short and concrete, leading with the first fact.
Rules:
- Use only the facts. Never invent anything; copy every number exactly as the facts write it.
- Keep the facts' order and leave none out.
- Spell the studio {BRAND}.
- Never mention code, files, servers, prompts, keys or secrets.
- No links, hashtags, quotes or markdown.
- Reply with the recap only."""
FORMS = {
    BULLETS: f"Write one line per fact, each at most {writing_limit(LINE_LIMIT)} characters.",
    STORY: f"Write the whole recap as one line of short sentences, at most {writing_limit(STORY_LIMIT)} characters.",
}
EMOJI_RULES = {EMOJI: "Start each line with one fitting emoji.", PLAIN: "Use no emoji."}


def title(variant: Variant) -> str:
    return f"{CALENDAR} {TITLE}" if variant.emoji == EMOJI else TITLE


def template(sections: list[Section], variant: Variant) -> str:
    with_emoji = variant.emoji == EMOJI
    if variant.form == STORY:
        story = " ".join(f"{section.line}." for section in sections)
        return f"{EMOJIS[sections[0].kind]} {story}" if with_emoji else story
    return "\n".join(f"{EMOJIS[section.kind] if with_emoji else BULLET} {section.line}" for section in sections)


def prompt(sections: list[Section], variant: Variant) -> str:
    facts = "\n".join(f"- {section.line}" for section in sections)
    return f"Facts:\n{facts}\n\nForm:\n- {FORMS[variant.form]}\n- {EMOJI_RULES[variant.emoji]}"


def checked_lines(text: str, facts: str, variant: Variant) -> list[str]:
    lines = [line.strip().lstrip(LIST_MARKS) for line in text.splitlines() if line.strip()]
    wanted = 1 if variant.form == STORY else len(variant.sections)
    if len(lines) != wanted:
        refuse(f"The recap has {len(lines)} lines, not {wanted}", text)
    if any(spelled != BRAND for spelled in BRAND_SPELLINGS.findall(text)):
        refuse(f"The recap misspells {BRAND}", text)
    if variant.emoji == PLAIN and emoji_count(text):
        refuse("The plain recap holds emoji", text)
    limit = STORY_LIMIT if variant.form == STORY else LINE_LIMIT
    return [validated_line(line, facts, limit) for line in lines]


def recap_check(facts: str, variant: Variant) -> Check:
    def checked(text: str) -> str:
        lines = checked_lines(text, facts, variant)
        if variant.form == BULLETS and variant.emoji == PLAIN:
            return "\n".join(f"{BULLET} {line}" for line in lines)
        return "\n".join(lines)

    return checked

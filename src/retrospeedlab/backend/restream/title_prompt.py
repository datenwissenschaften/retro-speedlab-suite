from ..narration.line import writing_limit
from .titles import CHALLENGE, FACTS, TITLE_LIMIT

STYLES = {
    FACTS: "Professional, concise and precise: name the game and the progress.",
    CHALLENGE: "Frame it as a short question or challenge to the viewers, and still name the game and the progress.",
}

SYSTEM = """You write the live stream title for an AI that speedruns {game}, an original 8-bit game designed by \
an AI: it tries millions of inputs, keeps the fastest route and proves every run by replaying it frame-exact from \
power-on. In a lab run, Claude, a coding assistant, works on the AI where it got stuck.
Rules:
- {style} No jokes, no hype words, no exclamation marks.
- At most {limit} characters, one line, no hashtags, no emojis.
- Use only facts from the data and never mislead: a partial run is a time "into" a level, not a finished run. \
Once the game is beaten, state the full run time and that the AI now shortens the level the data names.
- Copy every number and time exactly as the data writes it. Never invent numbers.
- Reply with the title only."""


def title_system(game: str, style: str) -> str:
    return SYSTEM.format(game=game, limit=writing_limit(TITLE_LIMIT), style=STYLES[style])


def title_prompt(facts: str, previous_title: str) -> str:
    return f"Data:\n{facts}\n\nCurrent title: {previous_title}\n\nWrite a new title that is different."

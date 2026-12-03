from ..narration.events import FASTER
from ..narration.facts import clock, spoken
from ..narration.moment import Moment

TITLE_LIMIT = 100
WON = "won"
LAB = "lab"
STUCK = "stuck"
PROGRESS = "progress"
FACTS = "facts"
CHALLENGE = "challenge"
FACT_TEMPLATES = {
    WON: (
        "{game} beaten by an AI in {time} | now shortening {level}",
        "AI speedrun of {game}: {time} from power-on | hunting fewer frames in {level}",
    ),
    LAB: (
        "AI speedruns {game} | {time} into {level} | Claude improves the AI live",
        "AI speedruns {game} | Claude at work on {level} | {time}",
    ),
    STUCK: (
        "AI speedruns {game} | {time} into {level} | searching past {stuck}",
        "AI speedruns {game} | {level}: new route past {stuck} wanted | {time}",
    ),
    FASTER: (
        "AI speedruns {game} | new best: {time} into {level}",
        "AI speedruns {game} | faster route: {time} into {level}",
    ),
    PROGRESS: (
        "AI speedruns {game} | {time} into {level}",
        "AI speedruns {game} | {level} at {time}",
    ),
}
CHALLENGE_TEMPLATES = {
    WON: (
        "Can you beat an AI's {time} in {game}? | it now shortens {level}",
        "{game}: the AI's run is {time} from power-on | can you beat it?",
    ),
    LAB: (
        "Can Claude get the AI further in {game}? | {time} into {level}",
        "{game}: Claude works on the AI at {level} | {time}",
    ),
    STUCK: (
        "Can the AI get past {stuck} in {game}? | {time} into {level}",
        "{game}: the AI searches past {stuck} | {time} into {level}",
    ),
    FASTER: (
        "{game}: the AI found a faster route | {time} into {level}",
        "New best in {game}: {time} into {level} | can you match it?",
    ),
    PROGRESS: (
        "Can you keep up with the AI in {game}? | {time} into {level}",
        "{game}: the AI is {time} into {level}",
    ),
}
TEMPLATES = {FACTS: FACT_TEMPLATES, CHALLENGE: CHALLENGE_TEMPLATES}


def _category(current: Moment, kind: str | None) -> str:
    if current.won:
        return WON
    if current.lab_active:
        return LAB
    if current.stuck is not None:
        return STUCK
    return FASTER if kind == FASTER else PROGRESS


def template_title(current: Moment, kind: str | None, rotation: int, style: str) -> str:
    templates = TEMPLATES[style][_category(current, kind)]
    values = {"game": current.game, "time": clock(current.seconds), "level": current.level}
    if current.stuck is not None:
        values["stuck"] = spoken(current.stuck.state)
    return templates[rotation % len(templates)].format(**values)

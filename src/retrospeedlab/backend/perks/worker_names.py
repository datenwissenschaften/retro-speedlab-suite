import math
import re
from datetime import datetime, timedelta

from better_profanity import profanity

from .board import NamedWorker, PerkBoard
from .redemption import Redemption, Rejected, only_answer

NAME = re.compile(r"[A-Za-z0-9]{3,12}")
WORD_BREAK = re.compile(r"(?<=[a-z])(?=[A-Z0-9])|(?<=[0-9])(?=[A-Za-z])")
SHORTEST_HIDDEN_WORD = 4
MILD_HIDDEN_WORDS = frozenset({"hell"})
NAMED_FOR = timedelta(hours=1)
MAX_NAMED = 4
MINUTE_SECONDS = 60


def hidden_words(name: str) -> list[str]:
    starts = range(len(name))
    parts = [name[start:end] for start in starts for end in range(start + SHORTEST_HIDDEN_WORD, len(name) + 1)]
    return [part for part in parts if part.lower() not in MILD_HIDDEN_WORDS]


def clean_name(text: str) -> str:
    if not NAME.fullmatch(text):
        raise Rejected("a worker name is 3 to 12 letters or digits, without spaces.")
    if any(profanity.contains_profanity(part) for part in [WORD_BREAK.sub(" ", text), *hidden_words(text)]):
        raise Rejected(f"{text} is not a name the stream can show.")
    return text


async def name_worker(board: PerkBoard, redemption: Redemption, now: datetime) -> str:
    name = clean_name(only_answer(redemption))
    perks = board.shown(now)
    if name.lower() in {worker.name.lower() for worker in perks.workers}:
        raise Rejected(f"a worker is already called {name}.")
    if len(perks.workers) >= MAX_NAMED:
        minutes = math.ceil((min(worker.until for worker in perks.workers) - now).total_seconds() / MINUTE_SECONDS)
        raise Rejected(f"all {MAX_NAMED} worker names are taken, the next one is free in {minutes} min.")
    named = NamedWorker(name=name, viewer=redemption.viewer, until=now + NAMED_FOR)
    board.keep(perks.model_copy(update={"workers": [*perks.workers, named]}))
    return f"a search worker is called {name} for the next hour. Watch for it on the search cam!"

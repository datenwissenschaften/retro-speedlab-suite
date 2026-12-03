import re
from collections import deque
from datetime import datetime

from better_profanity import profanity
from pydantic import BaseModel, ConfigDict

# The stream shows the latest answers; the question limit is the ask app's, the answer one fits the Oracle's screen.
SHOWN_ANSWERS = 10
MAX_QUESTION_CHARS = 300
MAX_ANSWER_CHARS = 700
LINK = re.compile(r"://|www\.", re.IGNORECASE)


class Spoken(BaseModel):
    """A visitor's question the Oracle answered on the web, without anything about the visitor."""

    model_config = ConfigDict(extra="forbid")

    question: str
    answer: str


class OracleAnswer(Spoken):
    at: datetime


class OracleAnswers(BaseModel):
    items: list[OracleAnswer]


def fit_for_stream(spoken: Spoken) -> bool:
    question = " ".join(spoken.question.split())
    if not question or len(question) > MAX_QUESTION_CHARS or LINK.search(question):
        return False
    if not spoken.answer.strip() or len(spoken.answer) > MAX_ANSWER_CHARS:
        return False
    return not profanity.contains_profanity(f"{question}\n{spoken.answer}")


class OracleFeed:
    def __init__(self, size: int) -> None:
        self.recent: deque[OracleAnswer] = deque(maxlen=size)

    def add(self, answer: OracleAnswer) -> None:
        self.recent.append(answer)

    def items(self) -> list[OracleAnswer]:
        return list(self.recent)

from datetime import UTC, datetime

from loguru import logger

from ..live.store import LiveStore
from ..narration.events import QUESTION
from ..narration.facts import facts
from ..narration.line import validated_line
from ..narration.openrouter import complete
from ..narration.retry import refusal_retry
from ..narration.watcher import live_moment
from ..streamelements.chat import say
from .answer import Answer
from .board import AnswerBoard
from .prompt import ANSWER_LIMIT, answer_prompt, answer_system
from .question import Question


class Answerer:
    def __init__(self, openrouter: dict[str, str], store: LiveStore, board: AnswerBoard) -> None:
        self.openrouter = openrouter
        self.store = store
        self.board = board

    async def answer(self, question: Question) -> Answer:
        moment = live_moment(self.store)
        if moment is None:
            raise LookupError("The run has not streamed yet")
        text = await self._write(moment.game, facts(None, moment, QUESTION), question)
        await say(f"@{question.viewer} {text}")
        answer = Answer(at=datetime.now(UTC), viewer=question.viewer, question=question.text, answer=text)
        self.board.add(answer)
        logger.info(f"Answered {question.viewer}: {text}")
        return answer

    @refusal_retry
    async def _write(self, game: str, data: str, question: Question) -> str:
        prompt = answer_prompt(data, question.viewer, question.text)
        written = await complete(self.openrouter, answer_system(game), prompt)
        return validated_line(written, f"{data}\n{question.text}", ANSWER_LIMIT)

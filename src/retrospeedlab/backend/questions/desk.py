import asyncio

from loguru import logger

from ..streamelements.chat import tell
from ..twitch.failures import FAILURES
from ..twitch.redemptions import RedemptionFeed, serve
from ..twitch.rewards import ASK_REWARD, CANCELED, FULFILLED
from .answerer import Answerer
from .question import Question, read_question

ANSWER_INTERVAL_SECONDS = 20


class QuestionDesk:
    def __init__(self, feed: RedemptionFeed, answerer: Answerer) -> None:
        self.feed = feed
        self.answerer = answerer

    async def run(self) -> None:
        await serve(self.feed, ASK_REWARD.title, self._settle_then_wait)

    async def _settle_then_wait(self, event: dict) -> None:
        await self.settle(read_question(event))
        await asyncio.sleep(ANSWER_INTERVAL_SECONDS)

    async def settle(self, question: Question) -> None:
        status = FULFILLED
        try:
            await self.answerer.answer(question)
        except FAILURES as error:
            logger.error(f"Ask the AI could not answer {question.viewer}, the points go back: {error!r}")
            await tell(f"@{question.viewer} I could not answer that from the live run's data. Your points are back.")
            status = CANCELED
        try:
            await self.feed.close(ASK_REWARD.title, question.redemption, status)
        except FAILURES as error:
            logger.error(f"Ask the AI could not close the redemption of {question.viewer}: {error!r}")

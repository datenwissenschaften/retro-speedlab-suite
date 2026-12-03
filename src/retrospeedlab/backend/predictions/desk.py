import asyncio
from datetime import datetime, timedelta
from pathlib import Path

from loguru import logger

from ..chat_commands.game_lines import cleared_levels
from ..database import utc_now
from ..live.router import live_game
from ..oauth.session import OAuthSession
from ..twitch.failures import FAILURES
from ..twitch.helix import broadcaster_id, helix_client
from ..twitch.predictions import (
    NO,
    PREDICTION_SCOPE,
    VOTING_SECONDS,
    YES,
    granted_scopes,
    open_prediction,
    resolve_prediction,
)
from .bet import Bet, ai_run, improved, keep_bet, question, stored_bet

BET_LENGTH = timedelta(hours=1)
CHECK_SECONDS = 60
MINUTE_SECONDS = 60
NO_SCOPE = "Predictions are not on yet: the owner has to sign Twitch in again to allow them."


class PredictionDesk:
    def __init__(self, twitch: OAuthSession, path: Path) -> None:
        self.twitch = twitch
        self.path = path
        self.bet = stored_bet(path)
        self.lock = asyncio.Lock()

    async def start(self, now: datetime) -> str:
        async with self.lock:
            if self.bet is not None:
                return f"A prediction is already running: {self.bet.title}"
            try:
                return await self._open(now)
            except FAILURES as error:
                logger.error(f"!predict could not open a Twitch prediction: {error!r}")
                return "Twitch did not open the prediction this time."

    async def _open(self, now: datetime) -> str:
        if PREDICTION_SCOPE not in await granted_scopes(self.twitch):
            logger.warning(f"!predict needs the Twitch scope {PREDICTION_SCOPE}: the owner signs Twitch in again")
            return NO_SCOPE
        game = live_game()
        run = None if game is None else await asyncio.to_thread(ai_run, game)
        if game is None or run is None:
            return "No run is on stream to predict right now."
        title = question(run)
        async with await helix_client(self.twitch) as client:
            opened = await open_prediction(client, await broadcaster_id(client), title)
        outcomes = {outcome["title"]: outcome["id"] for outcome in opened["outcomes"]}
        voting_ends = now + timedelta(seconds=VOTING_SECONDS)
        bet = Bet(
            id=opened["id"],
            game=game,
            title=title,
            yes=outcomes[YES],
            no=outcomes[NO],
            voting_ends=voting_ends,
            deadline=now + BET_LENGTH,
            cleared=cleared_levels(run),
            won=run.won,
            seconds=run.seconds,
        )
        self._keep(bet)
        logger.info(f"Twitch prediction opened on {game}: {title}")
        return f"Prediction open for {VOTING_SECONDS // MINUTE_SECONDS} minutes: {title} Vote with your channel points!"

    async def watch(self) -> None:
        while True:
            await asyncio.sleep(CHECK_SECONDS)
            try:
                await self.settle(utc_now())
            except FAILURES as error:
                logger.error(f"The Twitch prediction could not be resolved yet: {error!r}")

    async def settle(self, now: datetime) -> None:
        async with self.lock:
            bet = self.bet
            if bet is None or now < bet.voting_ends:
                return
            happened = improved(bet, await asyncio.to_thread(ai_run, bet.game))
            if not happened and now < bet.deadline:
                return
            async with await helix_client(self.twitch) as client:
                await resolve_prediction(client, await broadcaster_id(client), bet.id, bet.yes if happened else bet.no)
            logger.info(f"Twitch prediction resolved {YES if happened else NO}: {bet.title}")
            self._keep(None)

    def _keep(self, bet: Bet | None) -> None:
        keep_bet(self.path, bet)
        self.bet = bet

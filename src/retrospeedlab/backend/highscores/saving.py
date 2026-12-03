from cachetools import TTLCache
from loguru import logger
from sqlalchemy.orm import Session

from ..games.runs import stored_run
from ..players.model import Player
from ..share.facts import run_key
from ..tech_stack.model import CollectionGame
from .board import place_of
from .model import SavedRun, VerifiedRun
from .store import kept_best

CLAIM_SECONDS = 1800
CLAIMS = 1000

Claims = TTLCache[str, VerifiedRun]


def new_claims() -> Claims:
    return TTLCache(maxsize=CLAIMS, ttl=CLAIM_SECONDS)


def saved_run(session: Session, run: VerifiedRun, player: Player, game: CollectionGame) -> SavedRun:
    highscore, improved = kept_best(session, run, player.discord_id, player.board_name)
    place = place_of(session, highscore, stored_run(session, game))
    logger.info(f"Player {player.id} keeps {highscore.frames} frames on the {run.game} board at #{place}")
    return SavedRun(outcome="saved" if improved else "kept", place=place, run=run_key(highscore))

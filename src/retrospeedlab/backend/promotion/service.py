from dataclasses import dataclass
from urllib.parse import urlparse

from loguru import logger

from retrospeedlab.addresses import GAMES_URL, WWW_URL

from ..config import DISCORD, PROMOTION, VIDEO_DIR
from ..discord.settings import DiscordSettings
from ..engagement.settings import ENGAGEMENT
from .desk import PromotionDesk
from .publisher import Publisher
from .scout import PromotionScout
from .settings import PromotionSettings, PromotionSetup
from .upload import Uploader

GAMES_DIRECTORY = "games"
MEDIA_DIRECTORY = "promotion"


@dataclass(slots=True, frozen=True)
class Promotion:
    settings: PromotionSettings
    token: str
    desk: PromotionDesk
    scout: PromotionScout
    publisher: Publisher
    uploader: Uploader


def promotion(setup: PromotionSetup, discord: DiscordSettings | None) -> Promotion | None:
    unset = ", ".join(setup.missing)
    if setup.settings is None or discord is None:
        logger.info(f"Promotion is off: set {unset}")
        return None
    settings = setup.settings
    unset_note = f"; not set: {unset}" if unset else ""
    logger.info(f"Promotion drafts for {', '.join(settings.drafted)}{unset_note}")
    desk = PromotionDesk(settings, urlparse(GAMES_URL).netloc, VIDEO_DIR / MEDIA_DIRECTORY, ENGAGEMENT)
    scout = PromotionScout(desk, VIDEO_DIR / GAMES_DIRECTORY, WWW_URL, GAMES_URL)
    return Promotion(settings, discord.token, desk, scout, Publisher(settings), Uploader(settings))


PROMOTED = promotion(PROMOTION, DISCORD)

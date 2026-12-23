from dataclasses import dataclass

from loguru import logger

from ..config import PROMOTION, VIDEO_DIR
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
    desk: PromotionDesk
    scout: PromotionScout
    publisher: Publisher
    uploader: Uploader


def promotion(setup: PromotionSetup) -> Promotion | None:
    unset = ", ".join(setup.missing)
    if setup.settings is None:
        logger.info(f"Promotion is off: set {unset}")
        return None
    settings = setup.settings
    unset_note = f"; not set: {unset}" if unset else ""
    logger.info(f"Promotion drafts for {', '.join(settings.drafted)}{unset_note}")
    desk = PromotionDesk(settings, VIDEO_DIR / MEDIA_DIRECTORY, ENGAGEMENT)
    scout = PromotionScout(desk, VIDEO_DIR / GAMES_DIRECTORY)
    return Promotion(settings, desk, scout, Publisher(settings), Uploader(settings))


PROMOTED = promotion(PROMOTION)

from datetime import datetime
from typing import Any

from retrospeedlab import topics

from .drafts import PromotionDraft

DRAFTS_TOPIC = topics.PROMOTION_DRAFTS
METRICS_TOPIC = topics.PROMOTION_METRICS


def moment(at: datetime | None) -> str | None:
    return None if at is None else at.isoformat()


def draft_payload(draft: PromotionDraft) -> dict[str, Any]:
    return {
        "id": draft.id,
        "event": draft.event,
        "kind": draft.kind,
        "game": draft.game,
        "channel": draft.channel,
        "variant": draft.variant,
        "copy": draft.copy,
        "facts": draft.facts,
        "status": draft.status,
        "url": draft.url,
        "error": draft.error,
        "created": moment(draft.created),
        "decided": moment(draft.decided),
        "published": moment(draft.published),
    }

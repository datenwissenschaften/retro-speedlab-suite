from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from retrospeedlab import topics

from ..database import engine
from ..lakehouse.outbox import publish
from .event import PromotionEvent

USAGE_TOPIC = topics.PROMOTION_USAGE
INPUT_USD_PER_TOKEN = 0.10 / 1_000_000
OUTPUT_USD_PER_TOKEN = 0.50 / 1_000_000


@dataclass(frozen=True, slots=True)
class Spent:
    model: str
    input_tokens: int
    output_tokens: int

    @property
    def cost_usd(self) -> float:
        return self.input_tokens * INPUT_USD_PER_TOKEN + self.output_tokens * OUTPUT_USD_PER_TOKEN


def usage_payload(event: PromotionEvent, channels: list[str], spent: list[Spent]) -> dict[str, Any]:
    return {
        "event": event.key,
        "kind": event.kind,
        "game": event.game,
        "channels": channels,
        "calls": len(spent),
        "models": sorted({call.model for call in spent}),
        "input_tokens": sum(call.input_tokens for call in spent),
        "output_tokens": sum(call.output_tokens for call in spent),
        "cost_usd": sum(call.cost_usd for call in spent),
    }


def record_usage(event: PromotionEvent, channels: list[str], spent: list[Spent]) -> None:
    # a Short written without the model, like a story Short, still counts at no cost, so the lake compares it
    if not spent and not channels:
        return
    with Session(engine) as session:
        publish(session, USAGE_TOPIC, event.key, usage_payload(event, channels, spent))
        session.commit()

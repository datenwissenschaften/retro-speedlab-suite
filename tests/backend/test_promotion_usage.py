import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.lakehouse.outbox import LakeEvent
from retrospeedlab.backend.promotion.event import RECORD, PromotionEvent
from retrospeedlab.backend.promotion.usage import USAGE_TOPIC, Spent, record_usage

EVENT = PromotionEvent("record:comet_courier:1", RECORD, "comet_courier", ["Stage 1"], "https://site", None)


def test_the_claude_calls_of_a_draft_are_published_with_their_cost() -> None:
    record_usage(EVENT, ["bluesky"], [Spent("claude-haiku-5-5", 2000, 600), Spent("claude-haiku-5-5", 0, 400)])
    with Session(engine) as session:
        published = session.scalars(select(LakeEvent).where(LakeEvent.topic == USAGE_TOPIC)).all()
    payload = published[-1].payload
    assert (payload["calls"], payload["input_tokens"], payload["output_tokens"]) == (2, 2000, 1000)
    assert payload["channels"] == ["bluesky"]
    assert payload["cost_usd"] == pytest.approx(2000 * 0.10e-6 + 1000 * 0.50e-6)


def test_no_call_publishes_nothing() -> None:
    with Session(engine) as session:
        before = len(session.scalars(select(LakeEvent).where(LakeEvent.topic == USAGE_TOPIC)).all())
    record_usage(EVENT, [], [])
    with Session(engine) as session:
        assert len(session.scalars(select(LakeEvent).where(LakeEvent.topic == USAGE_TOPIC)).all()) == before


def test_a_short_written_without_the_model_counts_at_no_cost() -> None:
    record_usage(EVENT, ["youtube"], [])
    with Session(engine) as session:
        payload = session.scalars(select(LakeEvent).where(LakeEvent.topic == USAGE_TOPIC)).all()[-1].payload
    assert (payload["channels"], payload["calls"], payload["cost_usd"]) == (["youtube"], 0, 0)

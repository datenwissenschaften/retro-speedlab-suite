import json
from typing import Any

import pytest
from confluent_kafka import Message

from retrospeedlab.search import events
from retrospeedlab.search.settings import EventSettings

BOOTSTRAP = "kafka.test:9092"


class FakeProducer:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.produced: list[tuple[str, dict[str, Any], bytes]] = []
        self.full = False

    def produce(self, topic: str, value: bytes, key: bytes, on_delivery: Any) -> None:
        if self.full:
            raise BufferError
        self.produced.append((topic, json.loads(value), key))

    def poll(self, timeout: float) -> int:
        return 0


def kafka(monkeypatch: pytest.MonkeyPatch) -> events.KafkaEvents:
    monkeypatch.setattr(events, "Producer", FakeProducer)
    published = events.load_events(EventSettings(kafka=BOOTSTRAP))
    assert isinstance(published, events.KafkaEvents)
    return published


def test_without_kafka_the_search_publishes_nothing() -> None:
    assert isinstance(events.load_events(EventSettings(kafka=None)), events.Unpublished)


def test_with_kafka_every_event_goes_to_its_topic_keyed_by_the_game(monkeypatch: pytest.MonkeyPatch) -> None:
    published = kafka(monkeypatch)
    published.publish(events.STEPS, "walk", {"at": "2026-11-27T12:00:00.000+00:00", "kind": "found"})
    producer = published.producer
    assert isinstance(producer, FakeProducer)
    assert producer.config["bootstrap.servers"] == BOOTSTRAP
    [(topic, event, key)] = producer.produced
    assert (topic, key, event["payload"]["kind"], event["at"]) == (
        events.STEPS,
        b"walk",
        "found",
        "2026-11-27T12:00:00.000+00:00",
    )


def test_a_full_queue_drops_the_event_and_warns_until_kafka_takes_events_again(monkeypatch: pytest.MonkeyPatch) -> None:
    published = kafka(monkeypatch)
    producer = published.producer
    assert isinstance(producer, FakeProducer)
    producer.full = True
    published.publish(events.STEPS, "walk", {"at": "now"})
    assert published.failing and producer.produced == []
    published.delivered(None, Message(topic=events.STEPS))
    assert not published.failing

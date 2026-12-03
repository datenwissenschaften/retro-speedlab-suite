import json
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import uuid4

from confluent_kafka import KafkaError, Message, Producer
from loguru import logger

from retrospeedlab import topics
from retrospeedlab.search.settings import EventSettings, SearchConfig

ATTEMPTS = topics.RUNS_ATTEMPTS
STEPS = topics.RUNS_STEPS
RECORDS = topics.RUNS_RECORDS
TURN_MINUTES = topics.RUNS_TURN_MINUTES
POLICY_ROUNDS = topics.POLICY_ROUNDS
LAB_EVENTS = topics.LAB_EVENTS


class Events(Protocol):
    def publish(self, topic: str, key: str, payload: dict[str, Any]) -> None: ...


class Unpublished:
    def publish(self, topic: str, key: str, payload: dict[str, Any]) -> None:
        return None


QUEUED_EVENTS = 20000
LINGER_MILLISECONDS = 200
DELIVERY_MILLISECONDS = 120_000


class KafkaEvents:
    def __init__(self, bootstrap: str) -> None:
        self.producer = Producer(
            {
                "bootstrap.servers": bootstrap,
                "compression.type": "zstd",
                "linger.ms": LINGER_MILLISECONDS,
                "message.timeout.ms": DELIVERY_MILLISECONDS,
                "queue.buffering.max.messages": QUEUED_EVENTS,
            }
        )
        self.failing = False

    def publish(self, topic: str, key: str, payload: dict[str, Any]) -> None:
        event = {"topic": topic, "key": key, "at": payload["at"], "payload": payload}
        try:
            self.producer.produce(topic, json.dumps(event).encode(), key.encode(), on_delivery=self.delivered)
        except BufferError:
            self.failed(f"{QUEUED_EVENTS} events wait for Kafka; this {topic} event is dropped")
        self.producer.poll(0)

    def delivered(self, error: KafkaError | None, message: Message) -> None:
        if error is not None:
            self.failed(f"Kafka did not take a {message.topic()} event: {error.str()}")
            return
        if self.failing:
            logger.info("Kafka takes the events again")
        self.failing = False

    def failed(self, reason: str) -> None:
        if not self.failing:
            logger.warning(reason)
        self.failing = True


def load_events(settings: EventSettings) -> Events:
    if settings.kafka is None:
        return Unpublished()
    return KafkaEvents(settings.kafka)


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def run_attributes(settings: SearchConfig) -> dict[str, str]:
    game = settings.game
    return {
        "run": uuid4().hex,
        "game": game.id,
        "game_version": game.version,
        "release": settings.ui.release,
        "started_at": now(),
    }

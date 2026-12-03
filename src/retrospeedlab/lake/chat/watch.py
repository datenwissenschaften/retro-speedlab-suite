import json
import ssl
import threading
from datetime import UTC, datetime

from confluent_kafka import Producer
from loguru import logger

from retrospeedlab import topics
from retrospeedlab.addresses import TWITCH_CHANNEL
from retrospeedlab.lake.chat.irc import PING, PONG, connected, lines, sender
from retrospeedlab.lake.chat.minutes import MINUTE, ChatMinute, fresh_minute
from retrospeedlab.lake.chat.viewers import TOPIC as VIEWERS_TOPIC
from retrospeedlab.lake.chat.viewers import ViewerCounter
from retrospeedlab.lake.relay.producer import kafka_producer
from retrospeedlab.lake.settings import Settings

TOPIC = topics.CHAT_EVENTS
RECONNECT_SECONDS = 30.0
IGNORED_CHATTERS = frozenset({"streamelements", "sery_bot"})


def publish(producer: Producer, topic: str, channel: str, payload: dict[str, str | int | bool]) -> None:
    event = {"topic": topic, "key": channel, "at": payload["at"], "payload": payload}
    producer.produce(topic, json.dumps(event).encode("utf-8"), channel.encode("utf-8"))
    producer.poll(0)


def close_minute(producer: Producer, viewers: ViewerCounter, minute: ChatMinute, now: datetime) -> None:
    publish(producer, TOPIC, TWITCH_CHANNEL, minute.payload(TWITCH_CHANNEL, now))
    counted = viewers.counted(minute.started, now)
    if counted is not None:
        publish(producer, VIEWERS_TOPIC, TWITCH_CHANNEL, counted)


def listen(
    producer: Producer,
    viewers: ViewerCounter,
    connection: ssl.SSLSocket,
    stopped: threading.Event,
) -> None:
    listening_since = datetime.now(UTC)
    minute = fresh_minute(listening_since)
    for line in lines(connection):
        if stopped.is_set():
            return
        now = datetime.now(UTC)
        if now >= minute.started + MINUTE:
            if minute.started >= listening_since:
                close_minute(producer, viewers, minute, now)
            minute = fresh_minute(now)
        if line is None:
            continue
        if line.startswith(PING):
            connection.sendall(PONG)
            continue
        name = sender(line)
        if name is not None and name not in IGNORED_CHATTERS:
            minute.heard(name)


def watch_chat(settings: Settings, stopped: threading.Event) -> None:
    producer = kafka_producer(settings.kafka.bootstrap)
    viewers = ViewerCounter(settings.sources.twitch)
    logger.info("Counting the Twitch chat and viewers per minute, without names or messages")
    while not stopped.is_set():
        try:
            with connected(TWITCH_CHANNEL) as connection:
                listen(producer, viewers, connection, stopped)
        except (OSError, ConnectionError) as error:
            logger.warning(f"The chat connection broke: {error!r}; the minutes since are not counted")
            stopped.wait(RECONNECT_SECONDS)
    producer.flush(RECONNECT_SECONDS)

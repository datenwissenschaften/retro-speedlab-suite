import os
from datetime import UTC, datetime
from pathlib import Path

import anthropic
import httpx
from fastapi import FastAPI

from retrospeedlab.ask.app import create_app
from retrospeedlab.ask.desk import Desk
from retrospeedlab.ask.environment import ask_environment
from retrospeedlab.ask.feed import StreamFeed
from retrospeedlab.ask.proof import ProofOfWork
from retrospeedlab.ask.snapshot import Snapshot
from retrospeedlab.lake.ask.transport import SNAPSHOT_OBJECT, object_store

# Paths in the image: Dokku keeps /state across deploys, the Dockerfile copies the built page to /app/page.
STATE = Path("/state")
FILES = Path("/app/files")
SNAPSHOTS = "snapshots"
# The cheapest model writes and reviews the SQL; agentic-data-analyst prices it, so the daily budget counts real costs.
MODEL = "claude-haiku-5-5"


def utc_now() -> datetime:
    return datetime.now(UTC)


def app() -> FastAPI:
    environment = ask_environment(os.environ)
    store = object_store(environment.lake_access_key, environment.lake_secret_key)
    snapshot = Snapshot(store, SNAPSHOT_OBJECT, STATE / SNAPSHOTS)
    client = anthropic.AsyncAnthropic(api_key=environment.anthropic_key)
    desk = Desk(client, MODEL, snapshot, STATE, utc_now)
    feed = StreamFeed(httpx.AsyncClient(), environment.feed_key)
    return create_app(desk, ProofOfWork(environment.altcha_key), feed, FILES)

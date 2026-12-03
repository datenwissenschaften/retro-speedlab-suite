import os
from datetime import UTC, date, datetime
from pathlib import Path

import anthropic
from fastapi import FastAPI

from retrospeedlab.ask.app import create_app
from retrospeedlab.ask.desk import Desk
from retrospeedlab.ask.environment import ask_environment
from retrospeedlab.ask.snapshot import Snapshot
from retrospeedlab.lake.ask.transport import ASK_SNAPSHOT, SNAPSHOT_OBJECT, object_store

# Paths in the image: Dokku keeps /state across deploys, the Dockerfile copies the built page to /app/page.
STATE = Path("/state")
PAGE = Path("/app/page")


def utc_today() -> date:
    return datetime.now(UTC).date()


def app() -> FastAPI:
    environment = ask_environment(os.environ)
    store = object_store(environment.lake_access_key, environment.lake_secret_key)
    snapshot = Snapshot(store, SNAPSHOT_OBJECT, STATE / ASK_SNAPSHOT)
    client = anthropic.AsyncAnthropic(api_key=environment.anthropic_key)
    return create_app(Desk(client, environment.model, snapshot, STATE, utc_today), environment.discord_key, PAGE)

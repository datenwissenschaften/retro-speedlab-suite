import os
import tempfile
from collections.abc import Iterator
from datetime import date
from pathlib import Path

TEST_DIRECTORY = Path(tempfile.mkdtemp(prefix="retro-speedlab-backend-tests-"))
TEST_ENVIRONMENT = {
    "STAGE": "test",
    "DISCORD_CLIENT_ID": "discord-client",
    "DISCORD_CLIENT_SECRET": "discord-secret",
    "SSO_URL": "https://sso.example.com",
    "SSO_SECRET": "sso-secret",
    "DISCORD_OWNER_ID": "1001",
    "SSO_HOSTS": "tool.example.com, tool.example.org",
    "DATABASE_URL": f"sqlite:///{TEST_DIRECTORY / 'test.db'}",
    "UPLOAD_API_KEY": "upload-key",
    "STREAM_API_KEY": "stream-key",
    "VIDEO_DIR": str(TEST_DIRECTORY / "videos"),
    "BUGSINK_API_BASE": "https://bugs.example.com/api",
    "BUGSINK_API_TOKEN": "token",
    "BUGSINK_DSN": "",
    "BUGSINK_ALERTS_DSN": "https://alerts-key@bugs.example.com/12",
    "UPTIME_URL": "https://uptime.example.com",
    "GITHUB_TOKEN": "github-token",
    "GITHUB_WEBHOOK_SECRET": "webhook-secret",
    "PLAYER_SESSION_KEY": "player-session-key-for-the-test-suite",
    "OPS_SIGNING_KEY": "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
    "STREAM_ELEMENTS_JWT": "jwt",
    "CHAT_COMMAND_KEY": "chat-key",
    "STOPPED_ON_PURPOSE": "old-shop, old-api",
    "DISCORD_GUILD_ID": "900",
    "DISCORD_BEAT_AI_ROLE": "901",
    "LAKE_URL": str(TEST_DIRECTORY / "lake"),
    "LAKE_ENDPOINT": "http://127.0.0.1:1",
    "LAKE_ACCESS_KEY_ID": "lake-key",
    "LAKE_SECRET_ACCESS_KEY": "lake-secret",
}
TEST_RELEASE = "2026.1.1\n"
RELEASE_VERSION_FILE = Path(__file__).resolve().parents[2] / ".release-version"

# the backend reads its environment once on import; the other parts' tests must not see it
OUTSIDE_ENVIRONMENT = dict(os.environ)
os.environ.update(TEST_ENVIRONMENT)
RELEASE_VERSION_FILE.write_text(TEST_RELEASE, encoding="utf-8")
import retrospeedlab.backend.config  # noqa: E402, F401

os.environ.clear()
os.environ.update(OUTSIDE_ENVIRONMENT)

import pytest  # noqa: E402
from loguru import logger  # noqa: E402
from sqlalchemy import delete  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402


@pytest.fixture(autouse=True)
def backend_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in TEST_ENVIRONMENT.items():
        monkeypatch.setenv(name, value)


@pytest.fixture(autouse=True)
def empty_outbox() -> None:
    from retrospeedlab.backend import main  # noqa: F401  # registers every table before create_all
    from retrospeedlab.backend.database import Base, engine
    from retrospeedlab.backend.lakehouse import lake, outbox

    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.execute(delete(outbox.LakeEvent))
        session.commit()
    outbox.runs.sent.clear()
    lake.live_rows.clear()
    lake.served_rows.clear()
    lake.kept_rows.clear()


@pytest.fixture(autouse=True)
def autonomy_running(empty_outbox: None) -> None:
    from retrospeedlab.backend.autonomy.switch import SWITCH_ID, AutonomySwitch
    from retrospeedlab.backend.database import engine

    with Session(engine) as session:
        session.merge(AutonomySwitch(id=SWITCH_ID, paused=False))
        session.commit()


@pytest.fixture(autouse=True)
def known_games() -> None:
    from retrospeedlab.backend.games import collection
    from retrospeedlab.backend.tech_stack.collection import CollectionFile
    from retrospeedlab.backend.tech_stack.model import CollectionGame

    pilgrim = CollectionGame(
        number=1,
        slug="pixel-pilgrim",
        title="Pixel Pilgrim",
        version="1.0.0",
        released=date(2026, 11, 14),
        genre="Platformer",
        pitch="A pilgrim.",
    )
    collection.COLLECTION = CollectionFile(title="RetroSpeedLab24", games=[pilgrim])


@pytest.fixture(autouse=True)
def engagement_switched_off(monkeypatch: pytest.MonkeyPatch) -> None:
    from retrospeedlab.backend.engagement import router as engagement_router
    from retrospeedlab.backend.lakehouse import router as lakehouse_router
    from retrospeedlab.backend.promotion import service as promotion_service
    from retrospeedlab.backend.rotation import router as rotation_router

    from .switches import SWITCHED_OFF

    for module in (engagement_router, lakehouse_router, promotion_service, rotation_router):
        monkeypatch.setattr(module, "ENGAGEMENT", SWITCHED_OFF)


@pytest.fixture
def errors() -> Iterator[list[str]]:
    logged: list[str] = []
    sink = logger.add(lambda message: logged.append(message.record["message"]), level="ERROR")
    yield logged
    logger.remove(sink)

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMOTION_ENVIRONMENT = {
    "DISCORD_BOT_TOKEN": "bot-token",
    "DISCORD_RECORDS_CHANNEL": "1",
    "DISCORD_LAB_CHANNEL": "2",
    "DISCORD_CLIPS_CHANNEL": "3",
    "DISCORD_ANNOUNCEMENTS_CHANNEL": "4",
    "DISCORD_IDEAS_CHANNEL": "9",
    "DISCORD_RECORD_ROLE": "5",
    "DISCORD_LAB_ROLE": "6",
    "ANTHROPIC_API_KEY": "anthropic-key",
    "DISCORD_PROMOTION_CHANNEL": "7",
    "DISCORD_PUBLIC_KEY": "00" * 32,
    "DISCORD_OWNER_ID": "8",
}
STARTUP = """
import sys
from fastapi.routing import APIRoute
from retrospeedlab.backend.main import app
from retrospeedlab.backend.promotion.service import PROMOTED

assert PROMOTED is not None
routes = {route.path for route in app.routes if isinstance(route, APIRoute)}
sys.stdout.write(" ".join(sorted(path for path in routes if path.startswith("/promotion"))))
"""


def test_the_backend_starts_with_promotion_on_and_takes_discord_clicks(tmp_path: Path) -> None:
    environment = os.environ | PROMOTION_ENVIRONMENT | {"DATABASE_URL": f"sqlite:///{tmp_path / 'startup.db'}"}
    started = subprocess.run(
        [sys.executable, "-c", STARTUP],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert started.returncode == 0, started.stderr
    assert started.stdout == "/promotion/interactions"

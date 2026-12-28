import os
import re
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

from .articles.settings import ArticleKeys
from .badges.settings import BadgeSettings
from .discord.owner import OwnerChannel
from .discord.settings import DiscordSettings
from .highscores.settings import DiscordLogin
from .promotion.settings import SETTINGS_FILE as PROMOTION_FILE
from .promotion.settings import promotion_file, promotion_setup
from .restream.settings import RestreamSettings
from .sso.settings import SsoSettings
from .twitch.settings import TwitchSettings

load_dotenv()

INVALID_CALVER_MESSAGE = "APP_VERSION must be a valid CalVer in YYYY.M.D format"
APP_VERSION_PATH = Path(__file__).resolve().parents[3] / ".release-version"
POSTGRES_SCHEME = "postgres://"
SQLALCHEMY_POSTGRES_SCHEME = "postgresql+psycopg://"
ANTHROPIC_MODEL_PREFIX = "anthropic/"
CHANNEL_ID = re.compile(r"[0-9]+")
CHANNEL_SEPARATOR = ","
HOST_SEPARATOR = ","
PLAYER_SESSION_KEY_MIN_LENGTH = 32


def _read_app_version() -> str:
    app_version = APP_VERSION_PATH.read_text(encoding="utf-8").strip()
    parts = app_version.split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        raise ValueError(INVALID_CALVER_MESSAGE)

    year, month, day = (int(part) for part in parts)
    try:
        release_date = date(year, month, day)
    except ValueError as error:
        raise ValueError(INVALID_CALVER_MESSAGE) from error

    if app_version != f"{release_date.year:04d}.{release_date.month}.{release_date.day}":
        raise ValueError(INVALID_CALVER_MESSAGE)

    return app_version


def _database_url() -> str:
    url = os.environ["DATABASE_URL"]
    if url.startswith(POSTGRES_SCHEME):
        return SQLALCHEMY_POSTGRES_SCHEME + url.removeprefix(POSTGRES_SCHEME)
    return url


def _optional_settings(names: dict[str, str]) -> dict[str, str] | None:
    present = {key: os.environ[name] for key, name in names.items() if name in os.environ}
    if not present:
        return None
    if len(present) != len(names):
        raise ValueError(f"Set all of {', '.join(names.values())} or none of them")
    return present


def _player_session_key() -> bytes:
    key = os.environ["PLAYER_SESSION_KEY"]
    if len(key) < PLAYER_SESSION_KEY_MIN_LENGTH:
        raise ValueError(f"PLAYER_SESSION_KEY must be at least {PLAYER_SESSION_KEY_MIN_LENGTH} characters")
    return key.encode()


def _openrouter() -> dict[str, str] | None:
    settings = _optional_settings({"api_key": "OPENROUTER_API_KEY", "model": "OPENROUTER_MODEL"})
    if settings is not None and not settings["model"].startswith(ANTHROPIC_MODEL_PREFIX):
        raise ValueError(f"OPENROUTER_MODEL must be a Claude model starting with {ANTHROPIC_MODEL_PREFIX}")
    return settings


def _channel_ids(text: str) -> tuple[int, ...]:
    ids = [part.strip() for part in text.split(CHANNEL_SEPARATOR)]
    if not all(CHANNEL_ID.fullmatch(channel_id) for channel_id in ids):
        raise ValueError(f"RESTREAM_CHANNEL_IDS must be comma-separated Restream channel ids, not {text!r}")
    return tuple(int(channel_id) for channel_id in ids)


def _restream() -> RestreamSettings | None:
    settings = _optional_settings(
        {
            "client_id": "RESTREAM_CLIENT_ID",
            "client_secret": "RESTREAM_CLIENT_SECRET",
            "refresh_token": "RESTREAM_REFRESH_TOKEN",
            "channel_ids": "RESTREAM_CHANNEL_IDS",
        }
    )
    if settings is None:
        return None
    return RestreamSettings(
        client_id=settings["client_id"],
        client_secret=settings["client_secret"],
        refresh_token=settings["refresh_token"],
        channel_ids=_channel_ids(settings["channel_ids"]),
    )


def _discord() -> DiscordSettings | None:
    settings = _optional_settings(
        {
            "token": "DISCORD_BOT_TOKEN",
            "records_channel": "DISCORD_RECORDS_CHANNEL",
            "lab_channel": "DISCORD_LAB_CHANNEL",
            "clips_channel": "DISCORD_CLIPS_CHANNEL",
            "announcements_channel": "DISCORD_ANNOUNCEMENTS_CHANNEL",
            "ideas_channel": "DISCORD_IDEAS_CHANNEL",
            "record_role": "DISCORD_RECORD_ROLE",
            "lab_role": "DISCORD_LAB_ROLE",
        }
    )
    return None if settings is None else DiscordSettings(**settings)


def _discord_login() -> DiscordLogin | None:
    settings = _optional_settings({"client_id": "DISCORD_CLIENT_ID", "client_secret": "DISCORD_CLIENT_SECRET"})
    return None if settings is None else DiscordLogin(**settings)


def _sso(login: DiscordLogin | None) -> SsoSettings | None:
    names = {"url": "SSO_URL", "secret": "SSO_SECRET", "owner_id": "DISCORD_OWNER_ID", "hosts": "SSO_HOSTS"}
    settings = _optional_settings(names)
    if settings is None:
        return None
    if login is None:
        raise ValueError("SSO_URL needs DISCORD_CLIENT_ID and DISCORD_CLIENT_SECRET")
    hosts = frozenset(host.strip() for host in settings["hosts"].split(HOST_SEPARATOR))
    return SsoSettings(
        url=settings["url"].rstrip("/"),
        secret=settings["secret"],
        owner_id=settings["owner_id"],
        hosts=hosts,
        login=login,
    )


def _twitch() -> TwitchSettings | None:
    settings = _optional_settings({"client_id": "TWITCH_CLIENT_ID", "client_secret": "TWITCH_CLIENT_SECRET"})
    if settings is None:
        return None
    return TwitchSettings(client_id=settings["client_id"], client_secret=settings["client_secret"])


def _article_keys() -> ArticleKeys | None:
    names = {
        "website_token": "WEBSITE_GITHUB_TOKEN",
        "linkedin_client_id": "LINKEDIN_CLIENT_ID",
        "linkedin_client_secret": "LINKEDIN_CLIENT_SECRET",
        "devto_key": "DEVTO_API_KEY",
    }
    settings = _optional_settings(names)
    return None if settings is None else ArticleKeys(**settings)


APP_VERSION = _read_app_version()
STAGE = os.environ["STAGE"]
DATABASE_URL = _database_url()
UPLOAD_API_KEY = os.environ["UPLOAD_API_KEY"]
STREAM_API_KEY = os.environ["STREAM_API_KEY"]
VIDEO_DIR = Path(os.environ["VIDEO_DIR"])
BUGSINK_DSN = os.environ["BUGSINK_DSN"] if "BUGSINK_DSN" in os.environ else None
BUGSINK_API_BASE = os.environ["BUGSINK_API_BASE"].rstrip("/")
BUGSINK_API_TOKEN = os.environ["BUGSINK_API_TOKEN"]
BUGSINK_ALERTS_DSN = os.environ["BUGSINK_ALERTS_DSN"]
UPTIME_URL = os.environ["UPTIME_URL"].rstrip("/")
# comma-separated Dokku apps the owner stopped; the admin page shows them as off, not as broken
STOPPED_ON_PURPOSE = frozenset(name.strip() for name in os.environ.get("STOPPED_ON_PURPOSE", "").split(","))
STREAM_ELEMENTS_JWT = os.environ["STREAM_ELEMENTS_JWT"]
KUMA_WEBHOOK_TOKEN = os.environ["KUMA_WEBHOOK_TOKEN"] if "KUMA_WEBHOOK_TOKEN" in os.environ else None
# Shared with Ask me anything, which tells the stream what the Oracle answered.
ORACLE_FEED_KEY = os.environ["ORACLE_FEED_KEY"] if "ORACLE_FEED_KEY" in os.environ else None
CHAT_COMMAND_KEY = os.environ["CHAT_COMMAND_KEY"]
KOFI_VERIFICATION_TOKEN = os.environ["KOFI_VERIFICATION_TOKEN"] if "KOFI_VERIFICATION_TOKEN" in os.environ else None
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]
GITHUB_WEBHOOK_SECRET = os.environ["GITHUB_WEBHOOK_SECRET"]
OPS_SIGNING_KEY = os.environ["OPS_SIGNING_KEY"]
PLAYER_SESSION_KEY = _player_session_key()
LAKE_URL = os.environ["LAKE_URL"].rstrip("/")
LAKE_STORAGE = {
    "AWS_ENDPOINT_URL": os.environ["LAKE_ENDPOINT"],
    "AWS_ACCESS_KEY_ID": os.environ["LAKE_ACCESS_KEY_ID"],
    "AWS_SECRET_ACCESS_KEY": os.environ["LAKE_SECRET_ACCESS_KEY"],
    "AWS_REGION": "garage",
    "AWS_ALLOW_HTTP": "true",
    "AWS_VIRTUAL_HOSTED_STYLE_REQUEST": "false",
    # An unreachable lake fails in seconds instead of holding every API request for a minute of retries.
    "connect_timeout": "2s",
    "max_retries": "2",
    "retry_timeout": "10s",
}
RESTREAM = _restream()
OPENROUTER = _openrouter()
TWITCH = _twitch()
DISCORD = _discord()
TWITCH_CHAT_CHANNEL = os.environ["DISCORD_TWITCH_CHAT_CHANNEL"] if "DISCORD_TWITCH_CHAT_CHANNEL" in os.environ else None
BADGES = BadgeSettings(guild=os.environ["DISCORD_GUILD_ID"], beat_ai_role=os.environ["DISCORD_BEAT_AI_ROLE"])
DISCORD_LOGIN = _discord_login()
SSO = _sso(DISCORD_LOGIN)
DISCORD_OWNER = os.environ["DISCORD_OWNER_ID"]
# the owner's channel, which repo-steward reads; the backend tells the owner there what it shipped
OWNER = (
    None
    if DISCORD is None or "DISCORD_STEWARD_CHANNEL" not in os.environ
    else OwnerChannel(DISCORD.token, os.environ["DISCORD_STEWARD_CHANNEL"], DISCORD_OWNER)
)
ARTICLE_KEYS = _article_keys()
PROMOTION_SETTINGS = promotion_file(PROMOTION_FILE)
PROMOTION = promotion_setup(os.environ, PROMOTION_SETTINGS)
MUSIC = PROMOTION_SETTINGS.music

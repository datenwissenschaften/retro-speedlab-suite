from datetime import datetime

from retrospeedlab.lake.environment import secret
from retrospeedlab.search.settings import StrictSettings


class GithubSettings(StrictSettings):
    token: str


class UptimeSettings(StrictSettings):
    url: str


class TwitchSettings(StrictSettings):
    client_id: str
    client_secret: str


class DiscordSettings(StrictSettings):
    token: str
    channel: str


class UmamiSettings(StrictSettings):
    url: str
    username: str
    password: str
    website: str
    dropoff_since: datetime


class BugsinkSettings(StrictSettings):
    url: str
    token: str


class StreamElementsSettings(StrictSettings):
    token: str


class YoutubeSettings(StrictSettings):
    client_id: str
    client_secret: str
    refresh_token: str


class Sources(StrictSettings):
    github: GithubSettings
    uptime: UptimeSettings
    twitch: TwitchSettings
    discord: DiscordSettings
    umami: UmamiSettings
    bugsink: BugsinkSettings
    streamelements: StreamElementsSettings
    youtube: YoutubeSettings


def load_sources(
    github: GithubSettings,
    uptime: UptimeSettings,
    dropoff_since: datetime,
) -> Sources:
    return Sources(
        github=github,
        uptime=uptime,
        twitch=TwitchSettings(
            client_id=secret("TWITCH_CLIENT_ID"),
            client_secret=secret("TWITCH_CLIENT_SECRET"),
        ),
        discord=DiscordSettings(token=secret("DISCORD_BOT_TOKEN"), channel=secret("DISCORD_RECORDS_CHANNEL")),
        umami=UmamiSettings(
            url=secret("UMAMI_API_BASE"),
            username=secret("UMAMI_USERNAME"),
            password=secret("UMAMI_PASSWORD"),
            website=secret("UMAMI_WEBSITE_ID"),
            dropoff_since=dropoff_since,
        ),
        bugsink=BugsinkSettings(url=secret("BUGSINK_API_BASE"), token=secret("BUGSINK_API_TOKEN")),
        streamelements=StreamElementsSettings(token=secret("STREAM_ELEMENTS_JWT")),
        youtube=YoutubeSettings(
            client_id=secret("YOUTUBE_CLIENT_ID"),
            client_secret=secret("YOUTUBE_CLIENT_SECRET"),
            refresh_token=secret("YOUTUBE_REFRESH_TOKEN"),
        ),
    )

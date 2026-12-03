from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, NonNegativeFloat, PositiveFloat

from .event import Soundtrack

BLUESKY = "bluesky"
YOUTUBE = "youtube"
SETTINGS_FILE = Path(__file__).resolve().parents[1] / "promotion.yaml"
GAME_MUSIC = "game"
CORE = {
    "anthropic_key": "ANTHROPIC_API_KEY",
    "channel": "DISCORD_PROMOTION_CHANNEL",
    "public_key": "DISCORD_PUBLIC_KEY",
    "approver": "DISCORD_OWNER_ID",
}
CHANNELS = {
    BLUESKY: {"handle": "BLUESKY_HANDLE", "app_password": "BLUESKY_APP_PASSWORD"},
    YOUTUBE: {
        "client_id": "YOUTUBE_CLIENT_ID",
        "client_secret": "YOUTUBE_CLIENT_SECRET",
        "refresh_token": "YOUTUBE_UPLOAD_REFRESH_TOKEN",
    },
}


class Track(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    file: str
    start: NonNegativeFloat
    bpm: PositiveFloat


class Music(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    directory: Path
    games: dict[str, Track | Literal["game"]]

    def choice(self, game: str) -> Track | Literal["game"]:
        if game not in self.games:
            raise ValueError(f"promotion.yaml maps no music track to {game}")
        return self.games[game]

    def soundtrack(self, game: str) -> Soundtrack | None:
        track = self.choice(game)
        if track == GAME_MUSIC:
            return None
        music = self.directory / track.file
        if not music.is_file():
            raise FileNotFoundError(f"The music track {music} for {game} is missing")
        return Soundtrack(music, track.start, track.bpm)


class Bluesky(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    autopublish: bool


class PromotionFile(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    bluesky: Bluesky
    music: Music


@dataclass(slots=True, frozen=True)
class PromotionSettings:
    anthropic_key: str
    channel: str
    public_key: str
    approver: str
    bluesky_autopublish: bool
    channels: dict[str, dict[str, str]]

    @property
    def drafted(self) -> list[str]:
        youtube = [YOUTUBE] if YOUTUBE in self.channels else []
        return [*youtube, *([BLUESKY] if BLUESKY in self.channels and self.bluesky_autopublish else [])]


@dataclass(slots=True, frozen=True)
class PromotionSetup:
    settings: PromotionSettings | None
    missing: list[str]


def missing_names(environment: Mapping[str, str], names: dict[str, str]) -> list[str]:
    return [name for name in names.values() if name not in environment]


def read(environment: Mapping[str, str], names: dict[str, str]) -> dict[str, str]:
    return {key: environment[name] for key, name in names.items()}


def promotion_file(path: Path) -> PromotionFile:
    return PromotionFile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def promotion_setup(environment: Mapping[str, str], discord_bot: bool, promotion: PromotionFile) -> PromotionSetup:
    missing = [] if discord_bot else ["DISCORD_BOT_TOKEN and the DISCORD_* channels"]
    missing += missing_names(environment, CORE)
    channels = {
        channel: read(environment, names)
        for channel, names in CHANNELS.items()
        if not missing_names(environment, names)
    }
    unset = [name for names in CHANNELS.values() for name in missing_names(environment, names)]
    if missing:
        return PromotionSetup(None, missing + unset)
    core = read(environment, CORE)
    settings = PromotionSettings(
        anthropic_key=core["anthropic_key"],
        channel=core["channel"],
        public_key=core["public_key"],
        approver=core["approver"],
        bluesky_autopublish=promotion.bluesky.autopublish,
        channels=channels,
    )
    return PromotionSetup(settings, unset)

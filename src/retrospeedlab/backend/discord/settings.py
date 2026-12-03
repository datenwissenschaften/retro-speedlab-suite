from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class DiscordSettings:
    token: str
    records_channel: str
    lab_channel: str
    clips_channel: str
    announcements_channel: str
    ideas_channel: str
    record_role: str
    lab_role: str

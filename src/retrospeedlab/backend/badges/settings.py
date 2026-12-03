from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class BadgeSettings:
    guild: str
    beat_ai_role: str

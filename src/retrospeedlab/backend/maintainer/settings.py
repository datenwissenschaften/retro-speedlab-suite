from dataclasses import dataclass

from ..highscores.settings import DiscordLogin


@dataclass(slots=True, frozen=True)
class DecisionSettings:
    login: DiscordLogin
    owner_id: str

from collections.abc import Mapping
from dataclasses import dataclass

NAMES = {
    "anthropic_key": "ASK_ANTHROPIC_API_KEY",
    "model": "ASK_MODEL",
    "lake_access_key": "LAKE_ACCESS_KEY_ID",
    "lake_secret_key": "LAKE_SECRET_ACCESS_KEY",
    "discord_key": "ASK_DISCORD_KEY",
}


@dataclass(frozen=True, slots=True)
class AskEnvironment:
    anthropic_key: str
    # A cheap model, e.g. claude-haiku-4-5; it writes and reviews the SQL.
    model: str
    lake_access_key: str
    lake_secret_key: str
    # Shared with the backend, which asks on behalf of Discord users.
    discord_key: str


def ask_environment(environment: Mapping[str, str]) -> AskEnvironment:
    missing = [name for name in NAMES.values() if name not in environment]
    if missing:
        raise RuntimeError(f"Ask me anything needs {', '.join(missing)}")
    return AskEnvironment(**{field: environment[name] for field, name in NAMES.items()})

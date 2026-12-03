import random
from datetime import UTC, datetime

SEPARATOR = "|"


def seeded(*parts: str) -> random.Random:
    return random.Random(SEPARATOR.join(parts))


def period_of(moment: datetime) -> str:
    return moment.astimezone(UTC).replace(minute=0, second=0, microsecond=0).isoformat()

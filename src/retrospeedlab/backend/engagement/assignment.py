import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import blake2b

HASH_BYTES = 8
HASH_SPAN = 2 ** (8 * HASH_BYTES)
SEPARATOR = "|"


@dataclass(frozen=True, slots=True)
class Block:
    index: int
    start: datetime
    end: datetime


def unit_interval(*parts: str) -> float:
    digest = blake2b(SEPARATOR.join(parts).encode("utf-8"), digest_size=HASH_BYTES).digest()
    return int.from_bytes(digest) / HASH_SPAN


def seeded(*parts: str) -> random.Random:
    return random.Random(SEPARATOR.join(parts))


def in_holdout(surface: str, unit: str, share: float) -> bool:
    return unit_interval("holdout", surface, unit) < share


def period_of(moment: datetime) -> str:
    return moment.astimezone(UTC).replace(minute=0, second=0, microsecond=0).isoformat()


def visit_variant(experiment: str, variants: tuple[str, ...], visit: str) -> str:
    return variants[int(unit_interval("variant", experiment, visit) * len(variants))]


def block_at(moment: datetime, minutes: int) -> Block:
    length = timedelta(minutes=minutes)
    index = int(moment.timestamp() // length.total_seconds())
    start = datetime.fromtimestamp(index * length.total_seconds(), UTC)
    return Block(index, start, start + length)


def block_variant(experiment: str, variants: tuple[str, ...], block: Block) -> str:
    cycle, position = divmod(block.index, len(variants))
    order = list(variants)
    seeded("cycle", experiment, str(cycle)).shuffle(order)
    return order[position]

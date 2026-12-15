import os
from collections.abc import Iterator
from datetime import UTC, datetime

from sqlalchemy import DateTime, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from .config import DATABASE_URL

POOL_SIZE = 10
# anyio's 40 threads run the sync endpoints and asyncio's default executor runs to_thread
REQUEST_THREADS = 40
TO_THREAD_WORKERS = min(32, (os.cpu_count() or 1) + 4)
# threads holding every connection would block a sync query on the event loop that closes their sessions
engine = create_engine(
    DATABASE_URL,
    pool_size=POOL_SIZE,
    max_overflow=REQUEST_THREADS + TO_THREAD_WORKERS,
    pool_timeout=10,
    pool_pre_ping=True,
)


def utc_now() -> datetime:
    return datetime.now(UTC)


def as_utc(moment: datetime) -> datetime:
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


class Base(DeclarativeBase):
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session

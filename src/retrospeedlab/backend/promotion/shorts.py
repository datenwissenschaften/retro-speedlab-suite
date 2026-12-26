import asyncio
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import MUSIC
from ..database import engine, utc_now
from ..games.videos import PRUNE_SECONDS
from ..narration.line import Refusal
from .copy import VARIANTS, ShortCopy
from .dimensions import ENDING, ENDINGS
from .drafts import APPROVED, PUBLISHING, PromotionDraft, next_variant
from .event import Footage, PromotionEvent, Soundtrack
from .settings import YOUTUBE
from .short.hud import Hud, hud_of
from .short.render import Rendered, render_short, render_story, seconds_of
from .writer import Writer

FRAME_TOLERANCE_SECONDS = 0.05
FOOTAGE_POLL_SECONDS = 60
FOOTAGE_WAIT_POLLS = 30
RENDER_KEEP = timedelta(hours=48)
NEEDS_MEDIA = (APPROVED, PUBLISHING)


@dataclass(slots=True, frozen=True)
class Short:
    copy: ShortCopy
    variant: int
    rendered: Rendered
    dimensions: dict[str, str]


@dataclass(slots=True, frozen=True)
class ShortParts:
    hud: Hud
    soundtrack: Soundtrack | None


def short_parts(game: str | None) -> ShortParts:
    if game is None:
        raise Refusal("The event names no game for its Short")
    try:
        return ShortParts(hud_of(game), MUSIC.soundtrack(game))
    except (ValueError, FileNotFoundError) as error:
        raise Refusal(str(error)) from error


def shows_record(footage: Footage) -> bool:
    if not footage.video.is_file():
        return False
    return abs(seconds_of(footage.video) - footage.seconds) <= FRAME_TOLERANCE_SECONDS


async def recorded(footage: Footage) -> bool:
    for _ in range(FOOTAGE_WAIT_POLLS):
        if await asyncio.to_thread(shows_record, footage):
            return True
        await asyncio.sleep(FOOTAGE_POLL_SECONDS)
    logger.warning(f"Promotion: {footage.video.name} never showed the {footage.seconds:.2f} s record")
    return False


def rendered(
    footage: Footage, parts: ShortParts, copy: ShortCopy, variant: int, ending: str, directory: Path
) -> Rendered:
    return render_short(footage, parts.soundtrack, parts.hud, copy, copy.variants[variant], ending, directory)


async def make_short(
    writer: Writer,
    event: PromotionEvent,
    footage: Footage,
    parts: ShortParts,
    directory: Path,
    dimensions: dict[str, str],
) -> Short:
    copy = await writer.short(event, dimensions)
    with Session(engine) as session:
        variant = next_variant(session, YOUTUBE, VARIANTS)
    ending = ENDINGS[dimensions[ENDING]]
    video = await asyncio.to_thread(rendered, footage, parts, copy, variant, ending, directory)
    logger.info(f"Promotion: rendered the Short of {event.key} with hook variant {variant}, {dimensions}")
    return Short(copy, variant, video, dimensions)


async def make_story_short(
    event: PromotionEvent, footage: Footage, copy: ShortCopy, directory: Path, dimensions: dict[str, str]
) -> Short:
    with Session(engine) as session:
        variant = next_variant(session, YOUTUBE, VARIANTS)
    ending = ENDINGS[dimensions[ENDING]]
    video = await asyncio.to_thread(
        render_story, footage.video, footage.title, copy.variants[variant], ending, directory
    )
    logger.info(f"Promotion: rendered the story Short of {event.key} with title variant {variant}, {dimensions}")
    return Short(copy, variant, video, dimensions)


def stale_renders(media: Path, kept: set[Path], now: datetime) -> list[Path]:
    if not media.is_dir():
        return []
    return [
        folder
        for folder in sorted(media.iterdir())
        if folder not in kept and now - datetime.fromtimestamp(folder.stat().st_mtime, UTC) > RENDER_KEEP
    ]


def prune_renders(media: Path, now: datetime) -> None:
    with Session(engine) as session:
        needed = select(PromotionDraft.media).where(PromotionDraft.status.in_(NEEDS_MEDIA))
        kept = {Path(file).parent for file in session.scalars(needed) if file is not None}
    for folder in stale_renders(media, kept, now):
        shutil.rmtree(folder)
        logger.info(f"Promotion: removed the render {folder.name}, no open draft needs it")


async def prune_renders_regularly(media: Path) -> None:
    while True:
        await asyncio.to_thread(prune_renders, media, utc_now())
        await asyncio.sleep(PRUNE_SECONDS)

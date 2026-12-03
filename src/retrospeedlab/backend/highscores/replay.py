import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import BaseModel

from retrospeedlab.engine import verify
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.sources import import_root

from .model import PlayedRun, VerifiedRun
from .sandbox import sandbox_command, sandbox_environment

VERIFIER = verify.__name__
SOURCES = import_root(GAMES_COLLECTION)
REPLAY_TIMEOUT_SECONDS = 120.0
WAITING_AT_MOST = 3


class RejectedRun(ValueError):
    pass


class ReplayBusy(RuntimeError):
    pass


@dataclass(slots=True)
class ReplaySlot:
    waiting: int
    slot: asyncio.Semaphore

    @asynccontextmanager
    async def taken(self) -> AsyncIterator[None]:
        if self.waiting >= WAITING_AT_MOST:
            raise ReplayBusy
        self.waiting += 1
        try:
            await self.slot.acquire()
        finally:
            self.waiting -= 1
        try:
            yield
        finally:
            self.slot.release()


replaying = ReplaySlot(0, asyncio.Semaphore(1))


class Replay(BaseModel):
    cartridge: str
    version: str
    won_at: int | None


async def replayed(cartridge: str, root: Path, inputs: bytes) -> Replay:
    process = await asyncio.create_subprocess_exec(
        *sandbox_command(root, SOURCES, VERIFIER, cartridge),
        cwd=SOURCES,
        env=sandbox_environment(root),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        output, errors = await asyncio.wait_for(process.communicate(inputs), REPLAY_TIMEOUT_SECONDS)
    except TimeoutError:
        process.kill()
        await process.wait()
        raise
    if process.returncode != 0:
        raise RuntimeError(f"The replay of {cartridge} failed: {errors.decode()[-2000:]}")
    return Replay.model_validate(json.loads(output))


def checked(slug: str, run: PlayedRun, inputs: bytes, cartridge: str, replay: Replay) -> VerifiedRun:
    if replay.cartridge != cartridge:
        raise RuntimeError(f"The replay played {replay.cartridge}, not {cartridge}")
    if run.version != replay.version:
        raise RejectedRun(f"This run played version {run.version}; the game is at {replay.version} now")
    if replay.won_at is None:
        raise RejectedRun("The replay of these inputs does not win the game")
    if replay.won_at != run.frames or len(inputs) != run.frames:
        raise RejectedRun(f"The replay wins on frame {replay.won_at}, not on frame {run.frames}")
    return VerifiedRun(game=slug, version=replay.version, frames=replay.won_at, inputs=inputs)


async def verified_run(slug: str, run: PlayedRun, inputs: bytes) -> VerifiedRun:
    cartridge = cartridge_name(GAMES_COLLECTION, slug)
    async with replaying.taken():
        with TemporaryDirectory() as directory:
            replay = await replayed(cartridge, Path(directory), inputs)
    return checked(slug, run, inputs, cartridge, replay)

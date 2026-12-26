import asyncio
import os
import subprocess
import sys
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory

import imageio_ffmpeg
import msgspec
import numpy as np
from loguru import logger

from retrospeedlab.engine import cli
from retrospeedlab.engine.cartridge import BUTTONS, FRAME_RATE
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.engine.movie import Movie, record
from retrospeedlab.engine.sources import collection_package
from retrospeedlab.engine.video import Encoder

from ..live.video import VideoFile
from .collection import collection
from .videos import PRUNE_SECONDS, game_videos

STORY_MODULE = "story"
# a second and a half of the title, so the clip opens on the game's name and its title music
TITLE_FRAMES = 90
START = BUTTONS.index("START")
FFMPEG = "ffmpeg"
LOW_PRIORITY = ("nice", "-n", "19")
ERROR_TAIL = 2000
RENDER_ERRORS = (subprocess.CalledProcessError, OSError, ValueError)


def has_intro(slug: str) -> bool:
    return (GAMES_COLLECTION / slug / f"{STORY_MODULE}.py").is_file()


def intro_frames(slug: str) -> int:
    story = import_module(f"{collection_package(GAMES_COLLECTION)}.{slug}.{STORY_MODULE}")
    return TITLE_FRAMES + 1 + story.INTRO.frames


def intro_seconds(slug: str) -> float:
    return intro_frames(slug) / FRAME_RATE


def intro_movie(slug: str) -> Movie:
    pressed = np.zeros((intro_frames(slug), len(BUTTONS)), dtype=np.int8)
    pressed[TITLE_FRAMES, START] = 1
    return record(Console(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, slug), False), pressed)


def render_intro(slug: str, story: VideoFile) -> None:
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        movie, video = folder / "intro.movie", folder / "story.mp4"
        movie.write_bytes(msgspec.msgpack.encode(intro_movie(slug)))
        # the engine calls ffmpeg by name; the backend image has only imageio-ffmpeg's build
        (folder / FFMPEG).symlink_to(imageio_ffmpeg.get_ffmpeg_exe())
        environment = os.environ | {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"}
        command = [sys.executable, "-m", cli.__name__, "video", str(GAMES_COLLECTION), str(movie), str(video)]
        rendered = subprocess.run(
            [*LOW_PRIORITY, *command, Encoder.X264], env=environment, capture_output=True, text=True
        )
        if rendered.returncode != 0:
            raise ValueError(f"The intro of {slug} did not render: {rendered.stderr[-ERROR_TAIL:]}")
        story.save_part(0, video.read_bytes(), True)


async def render_intros_regularly() -> None:
    while True:
        for game in (await collection()).games:
            # shortcut: the clip is kept per major version, so a minor that changes the intro waits for the next major
            story = game_videos(game.slug, game.version).story
            if not has_intro(game.slug) or story.version is not None:
                continue
            try:
                await asyncio.to_thread(render_intro, game.slug, story)
            except RENDER_ERRORS as error:
                logger.error(f"Stories: the intro of {game.slug} was not rendered: {error}")
                continue
            logger.info(f"Stories: rendered the intro of {game.slug} {game.version}")
        await asyncio.sleep(PRUNE_SECONDS)

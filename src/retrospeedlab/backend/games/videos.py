import asyncio
import pathlib
import shutil
from enum import StrEnum
from threading import Lock
from typing import Annotated

from fastapi import HTTPException, Path, Request, status
from fastapi.responses import FileResponse
from loguru import logger

from ..config import VIDEO_DIR
from ..live.movie_memory import MovieMemory
from ..live.video import VideoFile
from ..request_body import capped_body
from .collection import collection, major

GAMES_DIRECTORY = "games"
LEVELS_DIRECTORY = "levels"
STORY_VIDEO = "story.mp4"
PRUNE_SECONDS = 3600
MAX_LEVELS = 32
PART_MAX_BYTES = 16 * 1024 * 1024
MP4 = "video/mp4"
NO_CACHE = "no-cache"
LevelNumber = Annotated[int, Path(ge=1, le=MAX_LEVELS)]
PartIndex = Annotated[int, Path(ge=0)]


class Screen(StrEnum):
    MOVIE = "movie"
    COMPARE = "compare"
    RUN = "run"


MISSING = {
    Screen.MOVIE: "No verified movie yet",
    Screen.COMPARE: "No segment got faster yet",
    Screen.RUN: "No full run video yet",
}


class GameVideos:
    def __init__(self, directory: pathlib.Path) -> None:
        self.screens = {screen: VideoFile(directory, f"{screen}.mp4") for screen in Screen}
        self.levels = {
            number: VideoFile(directory / LEVELS_DIRECTORY, f"{number}.mp4") for number in range(1, MAX_LEVELS + 1)
        }
        self.story = VideoFile(directory, STORY_VIDEO)
        self.memory = MovieMemory(directory)


shelves: dict[tuple[str, int], GameVideos] = {}
opening = Lock()


def shelf_directory(games: pathlib.Path, game: str, version: str) -> pathlib.Path:
    return games / game / str(major(version))


def game_videos(game: str, version: str) -> GameVideos:
    shelf = game, major(version)
    with opening:
        if shelf not in shelves:
            shelves[shelf] = GameVideos(shelf_directory(VIDEO_DIR / GAMES_DIRECTORY, game, version))
        return shelves[shelf]


def stale_videos(games: pathlib.Path, versions: dict[str, str]) -> list[pathlib.Path]:
    if not games.is_dir():
        return []
    kept = {shelf_directory(games, game, version) for game, version in versions.items()}
    folders = sorted(games.iterdir())
    stale = [folder for folder in folders if folder.name not in versions]
    beside = [entry for folder in folders if folder.name in versions for entry in sorted(folder.iterdir())]
    return stale + [entry for entry in beside if entry not in kept]


def prune_videos(games: pathlib.Path, versions: dict[str, str]) -> None:
    for path in stale_videos(games, versions):
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        logger.info(f"Videos: removed {path.relative_to(games)}, no current game version shows it")


async def prune_regularly() -> None:
    while True:
        published = await collection()
        await asyncio.to_thread(
            prune_videos, VIDEO_DIR / GAMES_DIRECTORY, {game.slug: game.version for game in published.games}
        )
        await asyncio.sleep(PRUNE_SECONDS)


def screen_response(videos: GameVideos, screen: Screen) -> FileResponse:
    return video_response(videos.screens[screen], MISSING[screen])


def story_response(videos: GameVideos) -> FileResponse:
    return video_response(videos.story, "No story intro yet")


def level_response(videos: GameVideos, number: int) -> FileResponse:
    return video_response(videos.levels[number], f"No best video of level {number} yet")


def video_response(video: VideoFile, missing: str) -> FileResponse:
    if video.version is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=missing)
    headers = {"Cache-Control": NO_CACHE, "ETag": f'"{video.version}"'}
    return FileResponse(video.path, media_type=MP4, headers=headers)


async def save_part(video: VideoFile, index: int, last: bool, content_type: str, request: Request) -> None:
    if content_type != MP4:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=f"A video part is {MP4}")
    try:
        await asyncio.to_thread(video.save_part, index, await capped_body(request, PART_MAX_BYTES), last)
    except FileNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Upload the video from part 0") from error
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail=str(error)) from error

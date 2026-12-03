import subprocess
from collections.abc import Iterator
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

import pyxel
import typer
from loguru import logger

from retrospeedlab.arcade.console import cartridge, frames, save_png
from retrospeedlab.engine.cartridge import FRAME_RATE, SCREEN_HEIGHT, SCREEN_WIDTH, Cartridge, Sound
from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import CueSheet, cued, mix
from retrospeedlab.games.speedrun.routes import load_route, route_frames

PIXEL_SCALE = 3
SHEET_COLUMNS = 8
SHEET_CELL = 72
SHEET_ZOOM = 2
SHEET_WIDTH = 80
SHEET_LABEL_HEIGHT = 8
SHEET_BACKGROUND = 1
SHEET_INK = 7
SHEET_BOX = 9
FILMSTRIP_FRAMES = 12
FILMSTRIP_COLUMNS = 4
FILMSTRIP_CELL_HEIGHT = SCREEN_HEIGHT + 2 * SHEET_LABEL_HEIGHT

app = typer.Typer()


def encoder(video: Path, soundtrack: Path) -> list[str]:
    scale = f"scale={SCREEN_WIDTH * PIXEL_SCALE}:{SCREEN_HEIGHT * PIXEL_SCALE}:flags=neighbor"
    source = [
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{SCREEN_WIDTH}x{SCREEN_HEIGHT}",
        "-r",
        str(round(FRAME_RATE)),
    ]
    sound = ["-i", str(soundtrack), "-c:a", "aac", "-b:a", "128k", "-shortest"]
    encoding = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"]
    return ["ffmpeg", "-loglevel", "error", "-y", *source, "-i", "pipe:", *sound, "-vf", scale, *encoding, str(video)]


def soundtrack(module: Cartridge, rams: list[bytes], folder: Path) -> Path:
    if not isinstance(module, Sound):
        raise ValueError(f"{module.TITLE} plays no sound for the video")
    sheet = CueSheet()
    with cued(sheet):
        for index, ram in enumerate(rams):
            sheet.frame = index
            module.play_sound(ram)
    full, _ = mix(sheet.cues, len(rams), folder)
    return full


def rams(slug: str, unlocked: bool, route: Path) -> Iterator[bytes]:
    return frames(cartridge(slug), unlocked, route_frames(load_route(route)))


@app.command()
def video(slug: str, unlocked: bool, route: Path, output: Path, skip: int, limit: int) -> None:
    route, output = route.resolve(), output.resolve()
    module = cartridge(slug)
    HEADLESS.stage(slug, module)
    output.parent.mkdir(parents=True, exist_ok=True)
    clip = list(islice(rams(slug, unlocked, route), skip, skip + limit))
    with (
        TemporaryDirectory() as folder,
        subprocess.Popen(encoder(output, soundtrack(module, clip, Path(folder))), stdin=subprocess.PIPE) as process,
    ):
        if process.stdin is None:
            raise RuntimeError("ffmpeg opened no input pipe")
        for ram in clip:
            process.stdin.write(HEADLESS.picture(slug, module, ram).tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError(f"ffmpeg failed to encode {output}")
    logger.info(f"Rendered {output}")


@app.command()
def stills(slug: str, unlocked: bool, route: Path, folder: Path, every: int) -> None:
    route, folder = route.resolve(), folder.resolve()
    module = cartridge(slug)
    HEADLESS.stage(slug, module)
    for index, ram in enumerate(rams(slug, unlocked, route)):
        if index % every == 0:
            module.draw(ram)
            save_png(folder / f"frame-{index:05d}.png", PIXEL_SCALE)
    logger.info(f"Saved stills to {folder}")


@app.command()
def sheet(slug: str, output: Path) -> None:
    output = output.resolve()
    module = cartridge(slug)
    HEADLESS.stage(slug, module)
    sprites: dict[str, tuple[int, int, int, int, int]] = module.SPRITES
    rows = (len(sprites) + SHEET_COLUMNS - 1) // SHEET_COLUMNS
    canvas = pyxel.Image(SHEET_COLUMNS * SHEET_WIDTH, rows * (SHEET_CELL + SHEET_LABEL_HEIGHT))
    canvas.cls(SHEET_BACKGROUND)
    for index, (name, (bank, x, y, width, height)) in enumerate(sprites.items()):
        left = index % SHEET_COLUMNS * SHEET_WIDTH
        top = index // SHEET_COLUMNS * (SHEET_CELL + SHEET_LABEL_HEIGHT)
        canvas.rectb(left + 1, top + 1, width * SHEET_ZOOM + 2, height * SHEET_ZOOM + 2, SHEET_BOX)
        canvas.blt(left + 2 + width // 2, top + 2 + height // 2, bank, x, y, width, height, scale=SHEET_ZOOM)
        canvas.text(left + 2, top + SHEET_CELL, name[:19], SHEET_INK)
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(output), PIXEL_SCALE)
    logger.info(f"Saved contact sheet {output}")


@app.command()
def filmstrip(slug: str, route: Path, output: Path) -> None:
    route, output = route.resolve(), output.resolve()
    held = [names for names, count in load_route(route) for _ in range(count)]
    picked = {(len(held) - 1) * index // (FILMSTRIP_FRAMES - 1) for index in range(FILMSTRIP_FRAMES)}
    module = cartridge(slug)
    HEADLESS.stage(slug, module)
    rows = (len(picked) + FILMSTRIP_COLUMNS - 1) // FILMSTRIP_COLUMNS
    canvas = pyxel.Image(FILMSTRIP_COLUMNS * SCREEN_WIDTH, rows * FILMSTRIP_CELL_HEIGHT)
    canvas.cls(SHEET_BACKGROUND)
    cells = 0
    for index, ram in enumerate(rams(slug, False, route)):
        if index not in picked:
            continue
        left, top = cells % FILMSTRIP_COLUMNS * SCREEN_WIDTH, cells // FILMSTRIP_COLUMNS * FILMSTRIP_CELL_HEIGHT
        module.draw(ram)
        canvas.blt(left, top, pyxel.screen, 0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
        canvas.text(left + 2, top + SCREEN_HEIGHT + 1, f"frame {index}", SHEET_INK)
        canvas.text(left + 2, top + SCREEN_HEIGHT + SHEET_LABEL_HEIGHT, held[index] or "no button", SHEET_INK)
        cells += 1
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(output), 1)
    logger.info(f"Saved filmstrip {output}")


if __name__ == "__main__":
    app()

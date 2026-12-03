import subprocess
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pyxel
import typer
from loguru import logger
from numpy.typing import NDArray

from retrospeedlab.engine.soundtrack import CueSheet, cued, mix
from retrospeedlab.games.blinkwisp import cartridge
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import format_route
from tests.games.blinkwisp.runs import FULL_RUN, full_run, lamplit_hall, started

SCREEN_WIDTH, SCREEN_HEIGHT, FRAME_RATE = 256, 240, 60
PIXEL_SCALE = 3
CHANNEL_SHIFTS = (16, 8, 0)
BYTE_MASK = 0xFF
SHEET_COLUMNS = 8
SHEET_CELL = 40
SHEET_LABEL = 8
SHEET_BACKGROUND = 2
SHEET_INK = 5
SHEET_BOX = 3

app = typer.Typer()


def start() -> None:
    pyxel.init(SCREEN_WIDTH, SCREEN_HEIGHT, title=cartridge.TITLE, fps=FRAME_RATE, headless=True)
    cartridge.load_assets()


def screen_rgb() -> NDArray[np.uint8]:
    colors = np.asarray(list(pyxel.colors), dtype=np.uint32)
    palette = np.stack([(colors >> shift) & BYTE_MASK for shift in CHANNEL_SHIFTS], axis=1).astype(np.uint8)
    indices = np.frombuffer(pyxel.screen.data_ptr(), dtype=np.uint8).reshape(SCREEN_HEIGHT, SCREEN_WIDTH)
    return palette[indices]


def scripted_presses() -> list[str]:
    pilot = started()
    lamplit_hall(pilot)
    pilot.press("", 120)
    return pilot.presses


def replay(presses: list[str]) -> Iterator[bytes]:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    for names in presses:
        cartridge.step(ram, buttons_of(names))
        yield bytes(ram)


def soundtrack(presses: list[str], folder: Path) -> Path:
    sheet = CueSheet()
    with cued(sheet):
        for frame, ram in enumerate(replay(presses)):
            sheet.frame = frame
            cartridge.play_sound(ram)
    full, _ = mix(sheet.cues, len(presses), folder)
    return full


def encoder(video: Path, audio: Path) -> list[str]:
    scale = f"scale={SCREEN_WIDTH * PIXEL_SCALE}:{SCREEN_HEIGHT * PIXEL_SCALE}:flags=neighbor"
    source = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SCREEN_WIDTH}x{SCREEN_HEIGHT}", "-r", str(FRAME_RATE)]
    encoding = [
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
    ]
    return [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        *source,
        "-i",
        "pipe:",
        "-i",
        str(audio),
        "-vf",
        scale,
        *encoding,
        str(video),
    ]


@app.command()
def route() -> None:
    FULL_RUN.parent.mkdir(parents=True, exist_ok=True)
    FULL_RUN.write_text(format_route(full_run()), encoding="utf-8")
    logger.info(f"Saved the full run to {FULL_RUN}")


@app.command()
def video(output: Path) -> None:
    start()
    presses = scripted_presses()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as folder:
        audio = soundtrack(presses, Path(folder))
        with subprocess.Popen(encoder(output, audio), stdin=subprocess.PIPE) as process:
            if process.stdin is None:
                raise RuntimeError("ffmpeg opened no input pipe")
            for ram in replay(presses):
                cartridge.draw(ram)
                process.stdin.write(screen_rgb().tobytes())
            process.stdin.close()
            if process.wait():
                raise RuntimeError(f"ffmpeg failed to encode {output}")
    logger.info(f"Rendered {len(presses)} frames to {output}")


@app.command()
def stills(folder: Path, every: int) -> None:
    start()
    folder.mkdir(parents=True, exist_ok=True)
    for index, ram in enumerate(replay(scripted_presses())):
        if index % every == 0:
            cartridge.draw(ram)
            pyxel.screen.save(str(folder / f"frame-{index:05d}.png"), PIXEL_SCALE)
    logger.info(f"Saved stills to {folder}")


@app.command()
def sheet(output: Path) -> None:
    start()
    rows = (len(cartridge.SPRITES) + SHEET_COLUMNS - 1) // SHEET_COLUMNS
    canvas = pyxel.Image(SHEET_COLUMNS * SHEET_CELL * 2, rows * (SHEET_CELL + SHEET_LABEL))
    canvas.cls(SHEET_BACKGROUND)
    for index, (name, (bank, x, y, width, height)) in enumerate(cartridge.SPRITES.items()):
        left = index % SHEET_COLUMNS * SHEET_CELL * 2
        top = index // SHEET_COLUMNS * (SHEET_CELL + SHEET_LABEL)
        canvas.rectb(left + 1, top + 1, width + 2, height + 2, SHEET_BOX)
        canvas.blt(left + 2, top + 2, bank, x, y, width, height)
        canvas.text(left + 2, top + SHEET_CELL - 2, name[:19], SHEET_INK)
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(output), PIXEL_SCALE)
    logger.info(f"Saved contact sheet {output}")


if __name__ == "__main__":
    app()

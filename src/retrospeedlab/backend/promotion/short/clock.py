import math
from pathlib import Path

from .layout import CLOCK_SIZE, CLOCK_TOP, FONTS, LEFT
from .timeline import FLASH_SECONDS, FRAME_SECONDS, Cut

FONT = FONTS / "Silkscreen-Bold.ttf"
RUNNING = "running.txt"
FINAL = "final.txt"
IVORY = "0xfff8e8"
GREEN = "0x3ddc84"
BRASS = "0xe6b85c"
INK = "0x120f12"
CENTISECONDS = 100
CENTISECONDS_PER_MINUTE = 6000
SECONDS_PER_MINUTE = 60
HALF_FRAME = FRAME_SECONDS / 2


def rounded(seconds: str) -> str:
    return f"floor(({seconds})*{CENTISECONDS}+0.5)"


def shown(seconds: float) -> str:
    minutes, centiseconds = divmod(math.floor(seconds * CENTISECONDS + 0.5), CENTISECONDS_PER_MINUTE)
    return f"{minutes}:{centiseconds // CENTISECONDS:02d}.{centiseconds % CENTISECONDS:02d}"


def ticking(origin: float) -> str:
    total = rounded(f"t+{origin:.6f}")
    minutes = f"%{{eif:floor({total}/{CENTISECONDS_PER_MINUTE}):d}}"
    seconds = f"%{{eif:mod(floor({total}/{CENTISECONDS}),{SECONDS_PER_MINUTE}):d:2}}"
    return f"{minutes}:{seconds}.%{{eif:mod({total},{CENTISECONDS}):d:2}}"


def write_clocks(cut: Cut, directory: Path) -> None:
    (directory / RUNNING).write_text(ticking(cut.start + FRAME_SECONDS - FLASH_SECONDS), encoding="utf-8")
    (directory / FINAL).write_text(shown(cut.end), encoding="utf-8")


def drawn(textfile: str, color: str, enable: str) -> str:
    return (
        f"drawtext=fontfile='{FONT.as_posix()}':textfile='{textfile}':x={LEFT}:y={CLOCK_TOP}:fontsize={CLOCK_SIZE}:"
        f"fontcolor={color}:borderw=6:bordercolor={INK}:shadowx=4:shadowy=4:shadowcolor={INK}:enable='{enable}'"
    )


def clocks(cut: Cut) -> str:
    running = f"between(t,{FLASH_SECONDS - HALF_FRAME:.4f},{cut.finish_at - HALF_FRAME:.4f})"
    return f"{drawn(RUNNING, IVORY, running)},{drawn(FINAL, GREEN, f'not({running})')}"

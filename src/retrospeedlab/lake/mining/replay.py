import os
import subprocess
import sys
from pathlib import Path

from retrospeedlab.engine.collection import GAMES_COLLECTION
from retrospeedlab.engine.sources import import_root

TRACE = "retrospeedlab.search.speedrun.trace"
LEVEL_CLOCK = "retrospeedlab.search.speedrun.level_clock"
INHERITED = ("PATH", "LD_LIBRARY_PATH")
ERROR_TAIL = 2000


def inherited() -> dict[str, str]:
    return {name: os.environ[name] for name in INHERITED if name in os.environ}


def ran(command: list[str], stdin: bytes, cwd: Path | None, environment: dict[str, str]) -> bytes:
    done = subprocess.run(command, input=stdin, capture_output=True, cwd=cwd, env=environment, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"{' '.join(command)} failed: {done.stderr.decode()[-ERROR_TAIL:]}")
    return done.stdout


def record_pieces(slug: str, record: Path) -> bytes:
    command = [sys.executable, "-m", TRACE, "pieces", str(GAMES_COLLECTION), slug, str(record)]
    return ran(command, b"", None, inherited())


def piece_traces(slug: str, pieces: bytes) -> bytes:
    command = [sys.executable, "-m", TRACE, "frames", str(GAMES_COLLECTION), slug]
    return ran(command, pieces, None, inherited())


def verified_by(app: Path, verifier: str, cartridge: str, inputs: bytes) -> bytes:
    return ran([sys.executable, "-E", "-s", "-m", verifier, cartridge], inputs, app, inherited())


def clocked_by(cartridge: str, inputs: bytes) -> bytes:
    return ran([sys.executable, "-m", LEVEL_CLOCK, cartridge], inputs, import_root(GAMES_COLLECTION), inherited())

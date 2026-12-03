import os
import sys
from pathlib import Path

GUARD = Path(__file__).with_name("guard.py")
INHERITED_ENVIRONMENT = ("PATH", "LD_LIBRARY_PATH")
SINGLE_THREAD = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}


def sandbox_environment(root: Path) -> dict[str, str]:
    inherited = {name: os.environ[name] for name in INHERITED_ENVIRONMENT if name in os.environ}
    return {**inherited, **SINGLE_THREAD, "HOME": str(root), "TMPDIR": str(root)}


def sandbox_command(root: Path, app: Path, verifier: str, cartridge: str) -> list[str]:
    return [sys.executable, "-I", "-B", str(GUARD), str(root), str(app), verifier, cartridge]

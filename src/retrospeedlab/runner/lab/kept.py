from pathlib import Path

import msgspec
from loguru import logger

from retrospeedlab.search.lab.save import LOADERS


def kept_files(game_dir: Path) -> dict[str, bytes | None]:
    return {name: (game_dir / name).read_bytes() if (game_dir / name).is_file() else None for name in LOADERS}


def restore(path: Path, content: bytes | None) -> None:
    if content is None:
        path.unlink(missing_ok=True)
        return
    path.write_bytes(content)


def restore_broken(game_dir: Path, kept: dict[str, bytes | None]) -> None:
    for name, load in LOADERS.items():
        try:
            load(game_dir / name)
        except (RuntimeError, msgspec.DecodeError, msgspec.ValidationError) as error:
            logger.warning(f"The lab left {name} unreadable, so the search keeps the one before: {error}")
            restore(game_dir / name, kept[name])

from pathlib import Path

import msgspec

from retrospeedlab.engine.atomic import READABLE, atomic_write

INDENT = 2


class UnlockFile:
    def __init__(self, path: Path) -> None:
        self.path = path

    def slugs(self) -> set[str]:
        if not self.path.is_file():
            return set()
        return set(msgspec.json.decode(self.path.read_bytes(), type=list[str]))

    def unlocked(self, slug: str) -> bool:
        return slug in self.slugs()

    def unlock(self, slug: str) -> None:
        names = msgspec.json.encode(sorted(self.slugs() | {slug}))
        atomic_write(self.path, msgspec.json.format(names, indent=INDENT), READABLE)

from datetime import datetime
from pathlib import Path

from pyarrow import fs


class Snapshot:
    """The lake's nightly export, downloaded next to the app; a new download replaces the file in one step."""

    def __init__(self, store: fs.FileSystem, source: str, path: Path):
        self.store = store
        self.source = source
        self.path = path
        self.modified: datetime | None = None

    def fetch(self) -> bool:
        """Download the snapshot when it changed; True when there is new data."""
        found = self.store.get_file_info(self.source)
        if found.type != fs.FileType.File:
            raise FileNotFoundError(f"The lake has not exported {self.source} yet")
        if found.mtime == self.modified:
            return False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        part = self.path.with_suffix(".part")
        fs.copy_files(self.source, str(part), source_filesystem=self.store, destination_filesystem=fs.LocalFileSystem())
        part.replace(self.path)
        self.modified = found.mtime
        return True

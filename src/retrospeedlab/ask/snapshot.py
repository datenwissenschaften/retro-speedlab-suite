from datetime import datetime
from pathlib import Path

from pyarrow import fs

SUFFIX = ".duckdb"


class Snapshot:
    """The lake's nightly export, downloaded next to the app. Each export gets a file of its own, because DuckDB keeps
    one locked database per path open in the process: a new export under the old name would fail to connect."""

    def __init__(self, store: fs.FileSystem, source: str, folder: Path):
        self.store = store
        self.source = source
        self.folder = folder
        self.file: Path | None = None
        self.modified: datetime | None = None

    @property
    def path(self) -> Path:
        if self.file is None:
            raise FileNotFoundError(f"{self.source} has not been downloaded yet")
        return self.file

    def fetch(self) -> bool:
        """Download the snapshot when it changed; True when there is new data."""
        found = self.store.get_file_info(self.source)
        if found.type != fs.FileType.File:
            raise FileNotFoundError(f"The lake has not exported {self.source} yet")
        if found.mtime == self.modified:
            return False
        self.folder.mkdir(parents=True, exist_ok=True)
        file = self.folder / f"{found.mtime_ns}{SUFFIX}"
        part = file.with_suffix(".part")
        fs.copy_files(self.source, str(part), source_filesystem=self.store, destination_filesystem=fs.LocalFileSystem())
        part.replace(file)
        # Answers still running keep reading the old file they opened.
        for old in self.folder.glob(f"*{SUFFIX}"):
            if old != file:
                old.unlink()
        self.file = file
        self.modified = found.mtime
        return True

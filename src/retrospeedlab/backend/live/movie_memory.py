from pathlib import Path
from threading import Lock

from .movie_ram import MovieRam

MEMORY_DIRECTORY = "movie-ram"
MEMORY_SUFFIX = ".json"
PARTIAL_SUFFIX = ".partial"
KEPT_MEMORIES = 32


class MovieMemory:
    def __init__(self, directory: Path) -> None:
        self.directory = directory / MEMORY_DIRECTORY
        self.directory.mkdir(parents=True, exist_ok=True)
        self.saving = Lock()

    def path(self, version: str) -> Path:
        return self.directory / f"{version}{MEMORY_SUFFIX}"

    def save(self, memory: MovieRam) -> None:
        with self.saving:
            path = self.path(memory.version)
            partial = path.with_name(f"{path.name}{PARTIAL_SUFFIX}")
            partial.write_text(memory.model_dump_json(), encoding="utf-8")
            partial.replace(path)
            kept = sorted(self.directory.glob(f"*{MEMORY_SUFFIX}"), key=lambda stored: stored.stat().st_mtime_ns)
            for stale in kept[:-KEPT_MEMORIES]:
                stale.unlink()

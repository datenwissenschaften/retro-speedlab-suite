import hashlib
from pathlib import Path
from threading import Lock

PARTIAL_SUFFIX = ".partial"
MAX_BYTES = 200 * 1024 * 1024
VERSION_LENGTH = 12


class VideoFile:
    def __init__(self, directory: Path, name: str) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / name
        self.partial = directory / f"{name}{PARTIAL_SUFFIX}"
        self.version = _version(self.path) if self.path.is_file() else None
        self.ends: list[int] = []
        self.saving = Lock()

    def save_part(self, index: int, body: bytes, last: bool) -> None:
        with self.saving:
            self._save_part(index, body, last)

    def _save_part(self, index: int, body: bytes, last: bool) -> None:
        if index > len(self.ends) or (index > 0 and not self.partial.is_file()):
            raise FileNotFoundError(self.partial)
        start = self.ends[index - 1] if index > 0 else 0
        if start + len(body) > MAX_BYTES:
            self.partial.unlink(missing_ok=True)
            self.ends.clear()
            raise ValueError(f"A video is an MP4 of at most {MAX_BYTES} bytes")
        with self.partial.open("r+b" if index > 0 else "wb") as target:
            target.seek(start)
            target.write(body)
            target.truncate()
        self.ends[index:] = [start + len(body)]
        if last:
            version = _version(self.partial)
            self.partial.replace(self.path)
            self.version = version
            self.ends.clear()


def _version(path: Path) -> str:
    with path.open("rb") as video:
        return hashlib.file_digest(video, "sha256").hexdigest()[:VERSION_LENGTH]

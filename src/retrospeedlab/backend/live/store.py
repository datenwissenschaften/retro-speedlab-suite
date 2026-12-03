import gzip
import json
from pathlib import Path

SNAPSHOT = "snapshot"
DOCUMENT_SUFFIX = ".json.gz"
PARTIAL_SUFFIX = ".partial"


class LiveStore:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        self.documents: dict[str, bytes] = {}
        self.snapshot: dict = {}
        path = self._document_path(SNAPSHOT)
        if path.is_file():
            body = path.read_bytes()
            self._keep(SNAPSHOT, body, json.loads(gzip.decompress(body)))

    def document(self, name: str) -> bytes:
        return self.documents[name]

    def metadata(self) -> dict:
        return self.snapshot["metadata"]

    def save_document(self, name: str, compressed: bytes) -> None:
        parsed = json.loads(gzip.decompress(compressed))
        _write(self._document_path(name), compressed)
        self._keep(name, compressed, parsed)

    def _keep(self, name: str, compressed: bytes, parsed: dict) -> None:
        self.documents[name] = compressed
        if name == SNAPSHOT:
            self.snapshot = parsed

    def _document_path(self, name: str) -> Path:
        return self.directory / f"{name}{DOCUMENT_SUFFIX}"


def _write(path: Path, body: bytes) -> None:
    partial = path.with_name(path.name + PARTIAL_SUFFIX)
    partial.write_bytes(body)
    partial.replace(path)

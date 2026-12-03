from pathlib import Path

from .model import PublishedSchedule

PARTIAL_SUFFIX = ".partial"


class ScheduleStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.published = PublishedSchedule.model_validate_json(path.read_bytes()) if path.is_file() else None

    def keep(self, published: PublishedSchedule) -> None:
        partial = self.path.with_name(self.path.name + PARTIAL_SUFFIX)
        partial.write_text(published.model_dump_json(), encoding="utf-8")
        partial.replace(self.path)
        self.published = published

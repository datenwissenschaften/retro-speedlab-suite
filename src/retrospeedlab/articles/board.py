import json
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

from repo_steward.state import saved

from retrospeedlab.articles.api import CONNECT_URL, ArticleApi
from retrospeedlab.articles.card import FINAL, Shown, article_notice, renew_notice

CARD_FILE = "card.json"
SEEN_FILE = "seen.json"
RENEW_FILE = "renew.json"
PAYLOADS_FILE = "payloads.json"
RENDERED = "rendered"

# a line for the owner's channel, and whether it needs the owner's own hand
Tell = Callable[[str, bool], None]


@dataclass(slots=True)
class Seen:
    body: str
    done: bool


def kept(folder: Path, shown: Shown) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    saved(folder / CARD_FILE, json.dumps(asdict(shown)))
    (folder / SEEN_FILE).unlink(missing_ok=True)


class ArticleBoard:
    def __init__(self, tell: Tell, api: ArticleApi, folder: Path, renew_days: int) -> None:
        self.tell = tell
        self.api = api
        self.folder = folder
        self.renew_within = timedelta(days=renew_days)

    def poll(self) -> None:
        for card in sorted(self.folder.glob(f"*/{CARD_FILE}")):
            self.show(card.parent)
        self.renew(datetime.now().astimezone())

    def show(self, folder: Path) -> None:
        seen_file = folder / SEEN_FILE
        seen = Seen(**json.loads(seen_file.read_text(encoding="utf-8"))) if seen_file.is_file() else Seen("", False)
        if seen.done:
            return
        shown = Shown(**json.loads((folder / CARD_FILE).read_text(encoding="utf-8")))
        state = self.api.state(folder.name)
        told = article_notice(shown, state)
        if told != seen.body:
            if state["status"] == RENDERED:
                saved(folder / PAYLOADS_FILE, json.dumps(state["payloads"], indent=2, ensure_ascii=False))
            self.tell(told, False)
            seen.body = told
        seen.done = state["status"] in FINAL
        saved(seen_file, json.dumps(asdict(seen)))

    def renew(self, now: datetime) -> None:
        linked = self.api.linkedin()
        path = self.folder / RENEW_FILE
        expires = None if linked["expires"] is None else datetime.fromisoformat(linked["expires"])
        due = expires is not None and expires - now < self.renew_within
        if due and expires is not None and not path.is_file():
            self.tell(renew_notice(f"{expires:%d %B %Y}", CONNECT_URL), True)
            path.parent.mkdir(parents=True, exist_ok=True)
            saved(path, json.dumps(expires.isoformat()))
        elif not due and path.is_file():
            path.unlink()

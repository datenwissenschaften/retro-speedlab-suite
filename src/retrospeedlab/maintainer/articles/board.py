import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

from retrospeedlab.maintainer.articles.api import CONNECT_URL, ArticleApi
from retrospeedlab.maintainer.articles.card import FINAL, Shown, article_card, renew_card
from retrospeedlab.maintainer.discord import Channel
from retrospeedlab.maintainer.state import saved

ARTICLES_DIR = "articles"
CARD_FILE = "card.json"
SEEN_FILE = "seen.json"
RENEW_FILE = "renew.json"
PAYLOADS_FILE = "payloads.json"
RENDERED = "rendered"
DRY_RUN_NOTE = "The exact website commit and API payloads Approve would send; nothing left the backend."


@dataclass(slots=True)
class Seen:
    body: str
    payloads: bool
    done: bool


def kept(folder: Path, message: str, shown: Shown) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    saved(folder / CARD_FILE, json.dumps({"message": message, "shown": asdict(shown)}))
    (folder / SEEN_FILE).unlink(missing_ok=True)


class ArticleBoard:
    def __init__(self, channel: Channel, api: ArticleApi, folder: Path, renew_days: int) -> None:
        self.channel = channel
        self.api = api
        self.folder = folder
        self.renew_within = timedelta(days=renew_days)

    def poll(self) -> None:
        for card in sorted(self.folder.glob(f"*/{CARD_FILE}")):
            self.show(card.parent)
        self.renew(datetime.now().astimezone())

    def show(self, folder: Path) -> None:
        seen_file = folder / SEEN_FILE
        seen = (
            Seen(**json.loads(seen_file.read_text(encoding="utf-8"))) if seen_file.is_file() else Seen("", False, False)
        )
        if seen.done:
            return
        card = json.loads((folder / CARD_FILE).read_text(encoding="utf-8"))
        state = self.api.state(folder.name)
        if state["status"] in FINAL:
            self.channel.inside(card["message"]).remove()
            self.channel.delete(card["message"])
            seen.done = True
            saved(seen_file, json.dumps(asdict(seen)))
            return
        body = article_card(Shown(**card["shown"]), state)
        if (shown := json.dumps(body, sort_keys=True)) != seen.body:
            self.channel.edit(card["message"], body)
            seen.body = shown
        if state["status"] == RENDERED and not seen.payloads:
            payloads = json.dumps(state["payloads"], indent=2, ensure_ascii=False).encode()
            self.channel.inside(card["message"]).attach(DRY_RUN_NOTE, {PAYLOADS_FILE: payloads})
        seen.payloads = state["status"] == RENDERED
        saved(seen_file, json.dumps(asdict(seen)))

    def renew(self, now: datetime) -> None:
        linked = self.api.linkedin()
        path = self.folder / RENEW_FILE
        expires = None if linked["expires"] is None else datetime.fromisoformat(linked["expires"])
        due = expires is not None and expires - now < self.renew_within
        if due and expires is not None and not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            message = self.channel.send(renew_card(f"{expires:%d %B %Y}", CONNECT_URL))
            saved(path, message)
        elif not due and path.is_file():
            self.channel.delete(path.read_text(encoding="utf-8"))
            path.unlink()

from agentic_data_analyst import Reply
from pydantic import BaseModel

from retrospeedlab.ask.games import GameShown, named


class PageShown(BaseModel):
    title: str
    url: str


class ReplyShown(BaseModel):
    text: str
    outcome: str
    # The docs pages the answer's searches found, each once.
    pages: list[PageShown]
    # The games the answer names, each with my record and its buttons on the page.
    games: list[GameShown]


def shown(reply: Reply, records: dict[str, float | None]) -> ReplyShown:
    passages = () if reply.answer is None else reply.answer.passages
    pages = {passage.url: passage.title for passage in passages}
    return ReplyShown(
        text=reply.text,
        outcome=reply.outcome,
        pages=[PageShown(title=title, url=url) for url, title in pages.items()],
        games=named(reply.text, records),
    )

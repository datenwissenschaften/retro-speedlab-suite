from agentic_data_analyst import Reply
from pydantic import BaseModel


class QueryShown(BaseModel):
    sql: str
    columns: list[str]
    rows: list[list[str | int | float | bool | None]]
    truncated: bool


class PageShown(BaseModel):
    title: str
    url: str


class ReplyShown(BaseModel):
    text: str
    outcome: str
    queries: list[QueryShown]
    # The docs pages the answer's searches found, each once.
    pages: list[PageShown]


def shown(reply: Reply) -> ReplyShown:
    queries = () if reply.answer is None else reply.answer.queries
    passages = () if reply.answer is None else reply.answer.passages
    pages = {passage.url: passage.title for passage in passages}
    return ReplyShown(
        text=reply.text,
        outcome=reply.outcome,
        queries=[
            QueryShown(
                sql=query.sql, columns=query.result.columns, rows=query.result.rows, truncated=query.result.truncated
            )
            for query in queries
        ],
        pages=[PageShown(title=title, url=url) for url, title in pages.items()],
    )

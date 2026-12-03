from pydantic import BaseModel

from .answer import Answer


class Answers(BaseModel):
    items: list[Answer]

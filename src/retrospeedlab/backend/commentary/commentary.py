from pydantic import BaseModel

from .line import CommentaryLine


class Commentary(BaseModel):
    lines: list[CommentaryLine]

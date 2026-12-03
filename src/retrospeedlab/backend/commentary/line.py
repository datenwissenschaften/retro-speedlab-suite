from datetime import datetime

from pydantic import BaseModel


class CommentaryLine(BaseModel):
    at: datetime
    kind: str
    text: str

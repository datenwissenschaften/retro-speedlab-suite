from datetime import datetime

from pydantic import BaseModel


class Answer(BaseModel):
    at: datetime
    viewer: str
    question: str
    answer: str

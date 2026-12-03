from collections import deque

from .answer import Answer


class AnswerBoard:
    def __init__(self, size: int) -> None:
        self.recent: deque[Answer] = deque(maxlen=size)

    def add(self, answer: Answer) -> None:
        self.recent.append(answer)

    def items(self) -> list[Answer]:
        return list(self.recent)

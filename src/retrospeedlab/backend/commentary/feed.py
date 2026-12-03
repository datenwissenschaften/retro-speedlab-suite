from collections import deque

from .line import CommentaryLine


class CommentaryFeed:
    def __init__(self, size: int) -> None:
        self.recent: deque[CommentaryLine] = deque(maxlen=size)

    def add(self, line: CommentaryLine) -> None:
        self.recent.append(line)

    def restart(self, line: CommentaryLine) -> None:
        self.recent.clear()
        self.recent.append(line)

    def lines(self) -> list[CommentaryLine]:
        return list(self.recent)

    def texts(self, count: int) -> list[str]:
        return [line.text for line in self.lines()[-count:]]

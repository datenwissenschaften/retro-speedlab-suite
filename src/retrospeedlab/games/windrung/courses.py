from dataclasses import dataclass, field

from retrospeedlab.games.windrung.codes import MARKS, START_MARK
from retrospeedlab.games.windrung.tuning import LAYERS, ROWS, VIEW_COLUMNS

MAILBOX_MARK = "M"


@dataclass(slots=True, frozen=True, eq=False)
class Course:
    rows: tuple[str, ...]
    winds: tuple[int, ...]
    theme: int
    gust: int
    width: int = field(init=False)
    grid: bytes = field(init=False)

    def __post_init__(self) -> None:
        widths = {len(row) for row in self.rows}
        if len(self.rows) != ROWS or len(widths) != 1 or min(widths) < VIEW_COLUMNS:
            raise ValueError(f"A course needs {ROWS} rows of one width of at least {VIEW_COLUMNS}, not {widths}")
        if len(self.winds) != LAYERS:
            raise ValueError(f"A course needs {LAYERS} winds, not {len(self.winds)}")
        marks = "".join(self.rows)
        unknown = set(marks) - set(MARKS)
        if unknown:
            raise ValueError(f"Unknown course marks {sorted(unknown)}")
        if marks.count(START_MARK) != 1 or marks.count(MAILBOX_MARK) != 1:
            raise ValueError("A course needs exactly one start and one mailbox")
        object.__setattr__(self, "width", len(self.rows[0]))
        object.__setattr__(self, "grid", bytes(MARKS[mark] for mark in marks))


@dataclass(slots=True, frozen=True)
class Sky:
    name: str
    courses: tuple[Course, ...]

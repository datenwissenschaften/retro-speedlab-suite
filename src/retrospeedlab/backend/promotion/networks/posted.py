from dataclasses import dataclass

LINK_TITLE = "Retro Speedlab"
LINK_DESCRIPTION = (
    "An AI designed 24 original 8-bit games and a separate speedrun AI plays them live. "
    "Every record replays from power-on."
)


@dataclass(slots=True, frozen=True)
class Posted:
    post_id: str
    url: str


@dataclass(slots=True, frozen=True)
class Performance:
    views: int | None
    likes: int
    reposts: int | None
    replies: int | None
    average_view_seconds: float | None
    subscribers_gained: int | None

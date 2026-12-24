import msgspec


class GameRun(msgspec.Struct, frozen=True):
    won: bool
    seconds: float


class Game(msgspec.Struct, frozen=True):
    slug: str
    title: str
    run: GameRun | None

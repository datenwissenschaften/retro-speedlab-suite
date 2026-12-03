from dataclasses import dataclass

from retrospeedlab.games.caromfist.codes import CLACKER, DECKHAND, HOOKMAN


@dataclass(slots=True, frozen=True)
class Crew:
    name: str
    health: int
    speed: int
    reach: int
    windup: int
    damage: int
    recover: int
    cooldown: int
    holds: tuple[int, ...]


CREWS = {
    DECKHAND: Crew("Deckhand", 4, 1, 20, 24, 2, 20, 40, (20, 20, 44, 64)),
    HOOKMAN: Crew("Hookman", 8, 1, 28, 30, 2, 24, 50, (26, 26, 26, 56)),
    CLACKER: Crew("Clacker", 2, 2, 16, 16, 1, 16, 30, (16, 16, 40)),
}

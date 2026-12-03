from dataclasses import dataclass

from retrospeedlab.games.zenith_rush.codes import FENCE, GNAT, LANCER, MINE, SHELL, STORM

SPRAY, RADIAL, VOLLEY, SUMMON, LANCE = range(5)
LEFT_GAP, MIDDLE_GAP, RIGHT_GAP = 64, 128, 192


@dataclass(slots=True, frozen=True)
class Attack:
    pattern: int
    windup: int
    volleys: int
    gap: int
    count: int
    spread: int
    speed: int
    rest: int
    kind: int

    @property
    def frames(self) -> int:
        return self.windup + self.volleys * self.gap + self.rest


@dataclass(slots=True, frozen=True)
class Phase:
    until: int
    armored: bool
    sway: int
    pace: int
    attacks: tuple[Attack, ...]


@dataclass(slots=True, frozen=True)
class Boss:
    name: str
    sprite: str
    hp: int
    half_width: int
    half_height: int
    home_y: int
    phases: tuple[Phase, ...]


def spray(windup: int, volleys: int, gap: int, count: int, spread: int, speed: int, rest: int) -> Attack:
    return Attack(SPRAY, windup, volleys, gap, count, spread, speed, rest, 0)


def radial(windup: int, volleys: int, gap: int, count: int, spin: int, speed: int, rest: int) -> Attack:
    return Attack(RADIAL, windup, volleys, gap, count, spin, speed, rest, 0)


def volley(windup: int, volleys: int, gap: int, count: int, spread: int, speed: int, rest: int) -> Attack:
    return Attack(VOLLEY, windup, volleys, gap, count, spread, speed, rest, 0)


def summon(windup: int, kind: int, spread: int, param: int, rest: int) -> Attack:
    return Attack(SUMMON, windup, 1, 1, 2, spread, param, rest, kind)


def lance(windup: int, volleys: int, gap: int, count: int, spread: int, rest: int) -> Attack:
    return Attack(LANCE, windup, volleys, gap, count, spread, 0, rest, 0)


THISTLE_BARON = Boss(
    "Thistle Baron",
    "Thistle Baron",
    300,
    22,
    12,
    46,
    (
        Phase(
            150,
            False,
            56,
            2,
            (spray(30, 2, 24, 3, 5, 22, 30), summon(20, GNAT, 44, 26, 40), spray(24, 5, 8, 1, 0, 26, 40)),
        ),
        Phase(
            0,
            False,
            76,
            3,
            (spray(26, 2, 22, 5, 5, 22, 26), radial(30, 1, 1, 10, 0, 18, 40), spray(20, 6, 7, 1, 0, 28, 36)),
        ),
    ),
)
LATTICE_LOOM = Boss(
    "Lattice Loom",
    "Lattice Loom",
    360,
    22,
    14,
    44,
    (
        Phase(
            180,
            False,
            48,
            2,
            (
                radial(30, 4, 14, 8, 3, 18, 30),
                summon(16, FENCE, LEFT_GAP, 0, 50),
                spray(24, 3, 16, 3, 5, 22, 40),
                summon(16, FENCE, RIGHT_GAP, 0, 50),
            ),
        ),
        Phase(
            0,
            False,
            70,
            3,
            (radial(24, 5, 10, 9, 3, 19, 24), summon(14, FENCE, MIDDLE_GAP, 0, 30), summon(20, LANCER, 150, 0, 40)),
        ),
    ),
)
CARAPEX = Boss(
    "Carapex",
    "Carapex",
    420,
    24,
    14,
    44,
    (
        Phase(220, True, 40, 2, (volley(30, 3, 26, 5, 6, 20, 30), spray(24, 2, 20, 3, 5, 24, 40))),
        Phase(
            0,
            False,
            72,
            3,
            (radial(26, 2, 30, 12, 2, 18, 20), spray(20, 3, 16, 5, 5, 24, 30), summon(16, SHELL, 50, 0, 40)),
        ),
    ),
)
THUNDERHEAD = Boss(
    "Thunderhead",
    "Thunderhead",
    480,
    24,
    12,
    42,
    (
        Phase(
            240,
            False,
            50,
            2,
            (lance(20, 1, 1, 1, 0, 50), spray(24, 3, 18, 3, 5, 22, 30), lance(20, 1, 1, 3, 44, 70)),
        ),
        Phase(
            0,
            False,
            80,
            3,
            (lance(16, 2, 36, 2, 64, 40), radial(26, 2, 24, 10, 3, 18, 30), summon(16, STORM, 64, 70, 60)),
        ),
    ),
)
MINEWRIGHT = Boss(
    "Minewright",
    "Minewright",
    540,
    22,
    14,
    44,
    (
        Phase(
            270,
            False,
            44,
            2,
            (summon(24, MINE, 28, 0, 40), radial(28, 1, 1, 10, 0, 18, 40), spray(22, 3, 16, 3, 5, 22, 40)),
        ),
        Phase(
            0,
            False,
            70,
            3,
            (summon(18, MINE, 34, 0, 24), volley(24, 3, 20, 5, 7, 20, 20), summon(18, MINE, 20, 0, 30)),
        ),
    ),
)
ZENITH = Boss(
    "Zenith",
    "Zenith",
    840,
    26,
    16,
    46,
    (
        Phase(
            600,
            True,
            36,
            2,
            (radial(28, 5, 12, 8, 4, 18, 24), summon(16, FENCE, MIDDLE_GAP, 0, 24), spray(20, 2, 20, 5, 5, 22, 30)),
        ),
        Phase(
            300,
            False,
            56,
            3,
            (lance(18, 2, 34, 2, 56, 30), spray(18, 6, 7, 1, 0, 28, 30), summon(14, LANCER, 150, 0, 40)),
        ),
        Phase(
            0,
            False,
            80,
            4,
            (summon(18, MINE, 30, 0, 20), radial(22, 3, 18, 14, 2, 19, 20), lance(16, 1, 1, 3, 48, 30)),
        ),
    ),
)
BOSSES = (THISTLE_BARON, LATTICE_LOOM, CARAPEX, THUNDERHEAD, MINEWRIGHT, ZENITH)

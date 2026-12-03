from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Lock:
    name: str
    quota: int
    gravity: int
    rise: int
    water: int
    surge: int
    seed: int
    debris: tuple[str, ...]


LOCKS = (
    Lock("MILLRACE", 14, 40, 1, 0, 0, 0x5C1E, ()),
    Lock(
        "REEDGATE",
        20,
        32,
        1,
        0,
        0,
        0x2EED,
        (
            "#..###..##",
            "##.####.##",
        ),
    ),
    Lock(
        "TANNERY",
        24,
        26,
        2,
        4,
        0,
        0x7A11,
        (
            "#........#",
            "##......##",
            "####..####",
        ),
    ),
    Lock(
        "OLD WEIR",
        32,
        20,
        2,
        4,
        0,
        0x0E1A,
        (
            "....##....",
            "....##....",
            "###.##.###",
            "###.##.###",
        ),
    ),
    Lock(
        "HERON CUT",
        36,
        16,
        2,
        16,
        0,
        0x4E20,
        (
            "..##..##..",
            "#.##..##.#",
            "#.###.##.#",
        ),
    ),
    Lock(
        "FLOOD GATE",
        42,
        14,
        3,
        8,
        6,
        0xF100,
        (
            "##.####.##",
            "##.####.##",
        ),
    ),
)
FINAL_LOCK = len(LOCKS) - 1

from dataclasses import dataclass

from retrospeedlab.games.drumfort.codes import BRUTE, FERROX, HELMBUG, NIBBLER, SCUTTLER, SKIPPER

KIND_LETTERS = {"n": NIBBLER, "s": SCUTTLER, "h": HELMBUG, "j": SKIPPER, "b": BRUTE, "F": FERROX}
PAUSE = "-"


@dataclass(slots=True, frozen=True)
class Spawn:
    kind: int
    lane: int
    gap: int


@dataclass(slots=True, frozen=True)
class Wave:
    spawns: tuple[Spawn, ...]


def wave(gap: int, text: str) -> Wave:
    spawns: list[Spawn] = []
    pause = 0
    for token in text.split():
        if token == PAUSE:
            pause += gap
            continue
        spawns.append(Spawn(KIND_LETTERS[token[0]], int(token[1]), gap + pause))
        pause = 0
    return Wave(tuple(spawns))


BRASS_MEADOW = (
    wave(40, "n2"),
    wave(50, "n1 n3"),
    wave(45, "n0 n2 n4 n2"),
    wave(40, "n1 n3 n2 - n0 n4 n2"),
    wave(30, "n2 n1 n3 n0 n4 - n2 n2 n1 n3"),
    wave(28, "n0 n4 n2 n1 n3 - n2 n0 n4 n1 n3 n2"),
)
COPPER_ORCHARD = (
    wave(40, "n1 s3"),
    wave(40, "s0 n2 s4 n2"),
    wave(35, "b2 n1 n3 s2"),
    wave(30, "s1 s3 b0 n4 n2 s2"),
    wave(26, "b1 b3 s0 s4 n2 n2 s1 s3"),
    wave(26, "s0 s4 b2 n1 n3 s2 b1 b3 n2"),
    wave(24, "b0 b2 b4 s1 s3 n0 n4 - s2 s2 b1 b3 n2"),
)
FOUNDRY_YARD = (
    wave(40, "h2 n1 n3"),
    wave(36, "h0 h4 s2 n1"),
    wave(32, "b2 h1 h3 s0 s4"),
    wave(30, "h2 h2 b1 s3 n0 n4 h2"),
    wave(24, "h0 h1 h2 h3 h4 - b2 s1 s3 h2"),
    wave(24, "h1 h3 b0 b4 s2 h2 n1 n3 h0 h4"),
    wave(22, "b1 b3 h0 h2 h4 s1 s3 - h1 h3 b2 b0 b4 h2"),
)
MOONLIT_GEARS = (
    wave(40, "j2 n1"),
    wave(36, "j0 j4 h2 n3"),
    wave(32, "j1 j3 b2 s0 s4"),
    wave(28, "h2 j1 j3 b0 j4 n2 s1"),
    wave(22, "j0 j1 j2 j3 j4 - b1 b3 h2 s0 s4"),
    wave(22, "j1 j3 h0 h4 b2 j2 s0 s4 j0 j4"),
    wave(20, "b0 b4 j1 j2 j3 h1 h3 - j0 j4 b2 s1 s3 h2 j2"),
)
GUTTER_STORM = (
    wave(36, "s1 j2 h3"),
    wave(28, "b2 j1 j3 s0 s4 h2"),
    wave(24, "b0 b4 h1 h3 j2 s2"),
    wave(22, "h0 h1 h2 h3 h4 j1 j3 b2"),
    wave(18, "b1 b3 j0 j4 s2 h0 h4 b2 j2"),
    wave(18, "h1 h3 j0 j4 b2 s1 s3 b0 b4 j2"),
    wave(16, "b1 b2 b3 j0 j4 h0 h4 - s1 s3 j1 j3 b0 b4 h2 j2"),
)
RUST_HEART = (
    wave(36, "n1 n3 s2 h0 h4"),
    wave(30, "j1 j3 b2 s0 s4"),
    wave(28, "h1 h3 b2 j0 j4 s1 s3"),
    wave(24, "b0 b4 j1 j3 h2 s0 s4 b2"),
    wave(60, "F2 - n0 n4 - s1 s3"),
)

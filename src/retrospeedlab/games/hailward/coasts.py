from dataclasses import dataclass

from retrospeedlab.games.hailward.palette import (
    FOAM,
    GULL,
    ICE,
    INK,
    MIST,
    NIGHT,
    RUST,
    SEA,
    SLATE,
    STORM,
    TIMBER,
)

Point = tuple[float, float]


@dataclass(slots=True, frozen=True)
class Coast:
    sky: tuple[tuple[int, int], ...]
    far: tuple[Point, ...]
    far_color: int
    far_rim: int
    far_lights: tuple[tuple[int, int], ...]
    grass: int
    soil: int
    strata: int
    roof: int
    wall: int
    rain: int
    prop: str


DUNES = ((96, 146), (120, 138), (150, 141), (176, 134), (204, 139), (232, 131), (256, 137), (256, 146))
NEEDLES = (
    (120, 146),
    (126, 128),
    (130, 146),
    (150, 146),
    (156, 112),
    (161, 146),
    (204, 146),
    (210, 120),
    (213, 104),
    (217, 122),
    (222, 146),
    (240, 146),
    (244, 132),
    (248, 146),
)
HILLS = ((96, 146), (112, 136), (140, 128), (168, 132), (190, 124), (220, 130), (256, 122), (256, 146))
GLACIER = (
    (96, 146),
    (100, 132),
    (128, 130),
    (132, 124),
    (170, 122),
    (174, 128),
    (206, 126),
    (210, 118),
    (256, 116),
    (256, 146),
)
PEAKS = (
    (96, 146),
    (110, 126),
    (124, 138),
    (146, 106),
    (162, 130),
    (180, 114),
    (200, 134),
    (226, 100),
    (244, 128),
    (256, 118),
    (256, 146),
)
FLAT = ((96, 146), (256, 146), (256, 146))

COASTS = (
    Coast(
        sky=((16, NIGHT), (72, STORM), (128, SLATE)),
        far=DUNES,
        far_color=STORM,
        far_rim=SLATE,
        far_lights=((150, 139), (153, 139), (208, 136)),
        grass=SEA,
        soil=TIMBER,
        strata=RUST,
        roof=RUST,
        wall=MIST,
        rain=26,
        prop="jetty",
    ),
    Coast(
        sky=((16, NIGHT), (88, STORM)),
        far=NEEDLES,
        far_color=SLATE,
        far_rim=GULL,
        far_lights=(),
        grass=SEA,
        soil=MIST,
        strata=GULL,
        roof=SLATE,
        wall=FOAM,
        rain=40,
        prop="stacks",
    ),
    Coast(
        sky=((16, STORM), (80, SLATE), (124, GULL)),
        far=HILLS,
        far_color=SLATE,
        far_rim=GULL,
        far_lights=((176, 128), (230, 127)),
        grass=SLATE,
        soil=GULL,
        strata=SLATE,
        roof=INK,
        wall=GULL,
        rain=30,
        prop="spire",
    ),
    Coast(
        sky=((16, SLATE), (96, GULL)),
        far=FLAT,
        far_color=GULL,
        far_rim=GULL,
        far_lights=(),
        grass=TIMBER,
        soil=TIMBER,
        strata=INK,
        roof=TIMBER,
        wall=SLATE,
        rain=20,
        prop="stilts",
    ),
    Coast(
        sky=((16, NIGHT), (64, STORM), (120, SLATE)),
        far=GLACIER,
        far_color=MIST,
        far_rim=ICE,
        far_lights=(),
        grass=FOAM,
        soil=SLATE,
        strata=MIST,
        roof=RUST,
        wall=MIST,
        rain=22,
        prop="snow",
    ),
    Coast(
        sky=((16, INK), (60, NIGHT), (110, STORM)),
        far=PEAKS,
        far_color=STORM,
        far_rim=SLATE,
        far_lights=(),
        grass=STORM,
        soil=INK,
        strata=SLATE,
        roof=RUST,
        wall=GULL,
        rain=48,
        prop="wreck",
    ),
    Coast(
        sky=((16, INK), (90, NIGHT)),
        far=FLAT,
        far_color=NIGHT,
        far_rim=NIGHT,
        far_lights=(),
        grass=SLATE,
        soil=STORM,
        strata=INK,
        roof=RUST,
        wall=MIST,
        rain=34,
        prop="bare",
    ),
)

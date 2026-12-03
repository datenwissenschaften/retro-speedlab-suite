from dataclasses import dataclass

from retrospeedlab.games.hailward.codes import DINGHY, SMACK, TRAWLER

GULLHAVEN, NEEDLES, SALTCOMBE, MURK, FLOE_GATE, THUNDER_SHELF, CROWN_ROCK = range(7)


@dataclass(slots=True, frozen=True)
class Fleet:
    quota: int
    afloat: int
    boats: tuple[int, ...]
    first_launch: int
    launch_gap: int


@dataclass(slots=True, frozen=True)
class Storm:
    every: int
    jitter: int
    shard_chance: int
    village_share: int
    boat_share: int


@dataclass(slots=True, frozen=True)
class Wind:
    base: int
    gust: int
    every: int


@dataclass(slots=True, frozen=True)
class SetPiece:
    fog: bool
    floes: int
    floe_every: int
    knot_every: int
    crown: bool


@dataclass(slots=True, frozen=True)
class Wave:
    name: str
    line: str
    coast: int
    song: int
    seed: int
    fleet: Fleet
    storm: Storm
    wind: Wind
    piece: SetPiece


CALM = Wind(base=0, gust=0, every=0)
PLAIN = SetPiece(fog=False, floes=0, floe_every=0, knot_every=0, crown=False)
WAVES = (
    Wave(
        name="GULLHAVEN",
        line="THE HERRING BOATS ARE LATE.",
        coast=GULLHAVEN,
        song=1,
        seed=0x1C07,
        fleet=Fleet(quota=9, afloat=2, boats=(SMACK, DINGHY), first_launch=60, launch_gap=150),
        storm=Storm(every=44, jitter=24, shard_chance=0, village_share=110, boat_share=70),
        wind=CALM,
        piece=PLAIN,
    ),
    Wave(
        name="THE NEEDLES",
        line="WIND'S BACKING WEST. MIND THE STACKS.",
        coast=NEEDLES,
        song=2,
        seed=0x2E51,
        fleet=Fleet(quota=10, afloat=2, boats=(DINGHY, TRAWLER, SMACK), first_launch=60, launch_gap=140),
        storm=Storm(every=38, jitter=20, shard_chance=0, village_share=110, boat_share=80),
        wind=Wind(base=0, gust=4, every=300),
        piece=PLAIN,
    ),
    Wave(
        name="SALTCOMBE",
        line="SHARDS TONIGHT. THEY SPLIT.",
        coast=SALTCOMBE,
        song=3,
        seed=0x3A9D,
        fleet=Fleet(quota=10, afloat=2, boats=(SMACK, SMACK, TRAWLER), first_launch=60, launch_gap=140),
        storm=Storm(every=40, jitter=18, shard_chance=72, village_share=100, boat_share=80),
        wind=Wind(base=3, gust=0, every=0),
        piece=PLAIN,
    ),
    Wave(
        name="MURK SOUND",
        line="CAN'T SEE THE BOW FROM THE STERN.",
        coast=MURK,
        song=4,
        seed=0x4B23,
        fleet=Fleet(quota=11, afloat=3, boats=(DINGHY, SMACK, DINGHY), first_launch=60, launch_gap=130),
        storm=Storm(every=40, jitter=18, shard_chance=40, village_share=100, boat_share=90),
        wind=Wind(base=-2, gust=0, every=0),
        piece=SetPiece(fog=True, floes=0, floe_every=0, knot_every=0, crown=False),
    ),
    Wave(
        name="FLOE GATE",
        line="THE ICE CAME DOWN THE SOUND AT NOON.",
        coast=FLOE_GATE,
        song=5,
        seed=0x5E77,
        fleet=Fleet(quota=10, afloat=2, boats=(TRAWLER, SMACK), first_launch=60, launch_gap=140),
        storm=Storm(every=42, jitter=18, shard_chance=48, village_share=100, boat_share=80),
        wind=Wind(base=-4, gust=0, every=0),
        piece=SetPiece(fog=False, floes=4, floe_every=240, knot_every=0, crown=False),
    ),
    Wave(
        name="THUNDER SHELF",
        line="THUNDERHEADS. BIG ONES.",
        coast=THUNDER_SHELF,
        song=6,
        seed=0x6F15,
        fleet=Fleet(quota=11, afloat=3, boats=(SMACK, TRAWLER, DINGHY), first_launch=60, launch_gap=130),
        storm=Storm(every=44, jitter=18, shard_chance=56, village_share=100, boat_share=90),
        wind=Wind(base=0, gust=4, every=360),
        piece=SetPiece(fog=False, floes=0, floe_every=0, knot_every=150, crown=False),
    ),
    Wave(
        name="THE HAILCROWN",
        line="IT WEARS THE STORM.",
        coast=CROWN_ROCK,
        song=7,
        seed=0x7C3B,
        fleet=Fleet(quota=0, afloat=0, boats=(SMACK,), first_launch=0, launch_gap=0),
        storm=Storm(every=70, jitter=24, shard_chance=0, village_share=110, boat_share=0),
        wind=Wind(base=0, gust=3, every=420),
        piece=SetPiece(fog=False, floes=0, floe_every=0, knot_every=0, crown=True),
    ),
)
LAST_WAVE = len(WAVES) - 1

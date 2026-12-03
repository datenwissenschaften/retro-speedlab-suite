from dataclasses import dataclass

from retrospeedlab.games.caromfist.codes import BALLAST, BRUISER, CRABHULK, CRATE

Cargo = tuple[tuple[int, int, int], ...]


@dataclass(slots=True, frozen=True)
class Lock:
    crew: str
    cap: int
    cargo: Cargo


@dataclass(slots=True, frozen=True)
class Boss:
    name: str
    body: int
    health: int
    charge: int
    adds: str


@dataclass(slots=True, frozen=True)
class District:
    name: str
    locks: tuple[Lock, Lock, Lock, Lock, Lock, Lock, Lock]
    boss: Boss


NO_CARGO: Cargo = ()
DISTRICTS = (
    District(
        "NETLOFT ROW",
        (
            Lock("DD", 2, NO_CARGO),
            Lock("DDD", 3, NO_CARGO),
            Lock("DCDC", 3, ((CRATE, 128, 176),)),
            Lock("DDCD", 3, ((CRATE, 96, 172), (CRATE, 160, 204))),
            Lock("DCDDC", 3, NO_CARGO),
            Lock("DDDCCD", 3, ((CRATE, 128, 188),)),
            Lock("D", 1, NO_CARGO),
        ),
        Boss("FOREMAN GAFF", BRUISER, 30, 3, "D"),
    ),
    District(
        "ROPEWALK",
        (
            Lock("DDC", 3, NO_CARGO),
            Lock("CCDD", 3, ((BALLAST, 128, 188),)),
            Lock("DHD", 3, ((CRATE, 96, 170),)),
            Lock("HDCD", 3, ((CRATE, 80, 176), (BALLAST, 176, 196))),
            Lock("CCHDD", 4, ((BALLAST, 128, 180),)),
            Lock("DHCDHC", 4, ((CRATE, 88, 200), (BALLAST, 168, 172))),
            Lock("C", 1, NO_CARGO),
        ),
        Boss("COILBACK", CRABHULK, 36, 3, "C"),
    ),
    District(
        "BRINE MARKET",
        (
            Lock("DDDD", 4, ((CRATE, 80, 172), (CRATE, 176, 204))),
            Lock("HDC", 3, NO_CARGO),
            Lock("CCCC", 4, ((BALLAST, 128, 188),)),
            Lock("DHDHD", 4, ((CRATE, 88, 180), (CRATE, 168, 200))),
            Lock("CCDHC", 4, ((BALLAST, 96, 188), (CRATE, 176, 172))),
            Lock("HCDHCD", 4, ((CRATE, 72, 176), (BALLAST, 128, 196), (CRATE, 184, 176))),
            Lock("D", 1, ((CRATE, 64, 200),)),
        ),
        Boss("OLD SALTCASK", BRUISER, 40, 4, "DH"),
    ),
    District(
        "RIVET DRYDOCK",
        (
            Lock("HDDH", 3, NO_CARGO),
            Lock("CCDCC", 4, ((BALLAST, 88, 176), (BALLAST, 168, 200))),
            Lock("HHD", 3, ((CRATE, 128, 188),)),
            Lock("CDHCD", 4, ((BALLAST, 128, 180),)),
            Lock("HHDCC", 4, ((CRATE, 80, 200), (BALLAST, 176, 176))),
            Lock("CHCHDC", 4, ((BALLAST, 96, 172), (BALLAST, 160, 204))),
            Lock("C", 1, ((BALLAST, 128, 172),)),
        ),
        Boss("THE RIVET CRAB", CRABHULK, 44, 4, "CD"),
    ),
    District(
        "LAMP QUAY",
        (
            Lock("DDHDD", 4, NO_CARGO),
            Lock("HCHC", 4, ((CRATE, 72, 180), (BALLAST, 184, 180))),
            Lock("DHHD", 3, ((CRATE, 128, 200),)),
            Lock("HCDHC", 4, ((BALLAST, 80, 176), (BALLAST, 176, 200))),
            Lock("DHHDH", 4, ((CRATE, 128, 188),)),
            Lock("HDHCHD", 4, ((CRATE, 88, 188), (BALLAST, 168, 188))),
            Lock("H", 1, NO_CARGO),
        ),
        Boss("LAMPWICK SAL", BRUISER, 48, 4, "HD"),
    ),
    District(
        "HARBOR OFFICE",
        (
            Lock("HDHD", 4, ((BALLAST, 128, 170),)),
            Lock("CCHH", 4, ((CRATE, 88, 200), (CRATE, 168, 176))),
            Lock("HHDD", 4, NO_CARGO),
            Lock("HCHCD", 4, ((BALLAST, 96, 180), (BALLAST, 160, 200))),
            Lock("HHDHH", 4, ((CRATE, 72, 188), (CRATE, 184, 176))),
            Lock("HHCDHHC", 4, ((BALLAST, 72, 176), (CRATE, 128, 200), (BALLAST, 184, 176))),
            Lock("DH", 2, ((BALLAST, 72, 188), (BALLAST, 184, 188))),
        ),
        Boss("THE HARBORMASTER", BRUISER, 64, 5, "HDC"),
    ),
)
DISTRICT_NAMES = tuple(district.name for district in DISTRICTS)
LAST_DISTRICT = len(DISTRICTS) - 1
BOSS_LOCK = 6
LOCKS_PER_DISTRICT = BOSS_LOCK + 1

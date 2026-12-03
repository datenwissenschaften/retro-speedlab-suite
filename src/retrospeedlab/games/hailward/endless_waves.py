from functools import cache

from retrospeedlab.games.hailward.codes import DINGHY, SMACK, TRAWLER
from retrospeedlab.games.hailward.waves import CALM, PLAIN, THUNDER_SHELF, Fleet, SetPiece, Storm, Wave, Wind
from retrospeedlab.games.shared.endless import level_seed, mixed

CAPPED_FROM = 12
COASTS = THUNDER_SHELF + 1
KINDS = (DINGHY, SMACK, TRAWLER)
FLOE_EVERY = 240
GUST_EVERY = 300


def ramp(number: int) -> int:
    return min(number, CAPPED_FROM)


def fleet_of(number: int, pick: int) -> Fleet:
    boats = tuple(KINDS[(pick >> shift) % len(KINDS)] for shift in (0, 3, 6))
    quota, afloat = 3 + ramp(number) // 3, 2 + int(ramp(number) >= CAPPED_FROM // 2)
    return Fleet(quota=quota, afloat=afloat, boats=boats, first_launch=60, launch_gap=150 - ramp(number) * 2)


def storm_of(number: int) -> Storm:
    every = 46 - ramp(number) * 2
    return Storm(every=every, jitter=18, shard_chance=ramp(number) * 7, village_share=100, boat_share=80)


def wind_of(number: int, pick: int) -> Wind:
    if ramp(number) < 2:
        return CALM
    if pick & 1:
        return Wind(base=0, gust=4 + ramp(number) // 3, every=GUST_EVERY)
    return Wind(base=pick % 7 - 3, gust=0, every=0)


def piece_of(number: int, pick: int) -> SetPiece:
    level = ramp(number)
    if level >= 3 and pick % 5 == 0:
        return SetPiece(fog=True, floes=0, floe_every=0, knot_every=0, crown=False)
    if level >= 4 and pick % 4 == 1:
        return SetPiece(fog=False, floes=2 + level // 4, floe_every=FLOE_EVERY, knot_every=0, crown=False)
    if level >= 5 and pick % 3 == 2:
        return SetPiece(fog=False, floes=0, floe_every=0, knot_every=130 - level * 2, crown=False)
    return PLAIN


def line_of(piece: SetPiece, wind: Wind) -> str:
    if piece.fog:
        return "FOG ON THE WATER."
    if piece.floes:
        return "ICE IN THE SOUND."
    if piece.knot_every:
        return "THUNDERHEADS ROLLING IN."
    return "GUSTING HARD." if wind.gust else "HAIL, AND MORE HAIL."


@cache
def endless_wave(seed: int, number: int) -> Wave:
    wave_seed = level_seed(seed, number) | 1
    pick = mixed(wave_seed)
    coast = pick % COASTS
    wind, piece = wind_of(number, pick >> 4), piece_of(number, pick >> 8)
    return Wave(
        name=f"SQUALL {number + 1}",
        line=line_of(piece, wind),
        coast=coast,
        song=1 + coast,
        seed=wave_seed,
        fleet=fleet_of(number, pick >> 12),
        storm=storm_of(number),
        wind=wind,
        piece=piece,
    )

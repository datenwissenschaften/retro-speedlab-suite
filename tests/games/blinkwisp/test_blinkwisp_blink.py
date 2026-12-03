from retrospeedlab.games.blinkwisp.blueprint import Room, compile_room
from retrospeedlab.games.blinkwisp.body import hero_center, place_hero
from retrospeedlab.games.blinkwisp.hands import use_hands
from retrospeedlab.games.blinkwisp.harm import shielded
from retrospeedlab.games.blinkwisp.layout import RAM_SIZE, WISP_COOLDOWN, WISP_FLYING
from retrospeedlab.games.blinkwisp.nell import update_nell
from retrospeedlab.games.blinkwisp.plans import RoomPlan
from retrospeedlab.games.blinkwisp.tuning import STRAIGHT_SPEED, TILE
from retrospeedlab.games.blinkwisp.tuning import WISP_COOLDOWN as COOLDOWN_FRAMES
from retrospeedlab.games.blinkwisp.wisp import update_wisp
from retrospeedlab.games.shared.pad import RIGHT, A

OPEN_HALL = compile_room(
    RoomPlan(("################", *("#..............#" for _ in range(11)), "################"), ())
)
START = (24, 104)
CHAIN_FRAMES = 96
HOP_FLIGHTS = range(1, TILE // STRAIGHT_SPEED + 1)
LONG_FLIGHT = 30


def frame(ram: bytearray, room: Room, held: int, pressed: int) -> None:
    update_nell(ram, room, held)
    use_hands(ram, room, pressed)
    update_wisp(ram, room)


def chain_plan(ram: bytearray, flight: int) -> list[int]:
    if ram[WISP_FLYING] or ram[WISP_COOLDOWN]:
        return [RIGHT]
    return [RIGHT | A, *(RIGHT for _ in range(flight)), RIGHT | A, RIGHT]


def chained(flight: int) -> tuple[int, int]:
    ram = bytearray(RAM_SIZE)
    place_hero(ram, *START)
    plan: list[int] = []
    shielded_frames = 0
    for _ in range(CHAIN_FRAMES):
        plan = plan or chain_plan(ram, flight)
        held = plan.pop(0)
        frame(ram, OPEN_HALL, held, held & A)
        shielded_frames += shielded(ram)
    return hero_center(ram)[0] - START[0], shielded_frames


def walked(frames: int) -> int:
    ram = bytearray(RAM_SIZE)
    place_hero(ram, *START)
    for _ in range(frames):
        frame(ram, OPEN_HALL, RIGHT, 0)
    return hero_center(ram)[0] - START[0]


def test_a_chain_of_hops_is_slower_than_walking() -> None:
    walk = walked(CHAIN_FRAMES)
    assert all(chained(flight)[0] < walk for flight in HOP_FLIGHTS)


def test_a_throw_and_blink_chain_leaves_nell_unshielded_half_the_time() -> None:
    assert all(chained(flight)[1] * 2 <= CHAIN_FRAMES for flight in (*HOP_FLIGHTS, LONG_FLIGHT))


def test_a_long_blink_still_outruns_walking() -> None:
    ram = bytearray(RAM_SIZE)
    place_hero(ram, *START)
    frame(ram, OPEN_HALL, RIGHT, A)
    for _ in range(LONG_FLIGHT):
        frame(ram, OPEN_HALL, RIGHT, 0)
    frame(ram, OPEN_HALL, RIGHT, A)
    assert hero_center(ram)[0] - START[0] > walked(LONG_FLIGHT + 2)


def test_nell_reforms_before_she_walks_or_throws_again() -> None:
    ram = bytearray(RAM_SIZE)
    place_hero(ram, *START)
    frame(ram, OPEN_HALL, RIGHT, A)
    frame(ram, OPEN_HALL, RIGHT, 0)
    frame(ram, OPEN_HALL, RIGHT, A)
    landed = hero_center(ram)
    frame(ram, OPEN_HALL, RIGHT, 0)
    frame(ram, OPEN_HALL, RIGHT, A)
    assert hero_center(ram) == landed
    assert not ram[WISP_FLYING]
    assert ram[WISP_COOLDOWN] > COOLDOWN_FRAMES

import pytest

from retrospeedlab.games.blinkwisp import cartridge
from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.codes import BRAZIER, FLOOR
from retrospeedlab.games.blinkwisp.grid import cell_at, on_screen
from retrospeedlab.games.blinkwisp.layout import LIT, WISP_FLYING, WISP_LIFE, WISP_X, WISP_Y
from retrospeedlab.games.blinkwisp.tuning import COLUMNS, ROOM_HEIGHT, ROOM_WIDTH, ROWS, TILE, WISP_HALF
from retrospeedlab.games.blinkwisp.wisp import heading, set_heading, update_wisp, wisp_center
from retrospeedlab.games.shared.ram import set_word, word

FLIGHT_FRAMES = 40
MIDDLE_X, MIDDLE_Y = ROOM_WIDTH // 2, ROOM_HEIGHT // 2
HEADINGS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1))
WRAPPED_ROW = 6


def open_room(braziers: tuple[int, ...]) -> Room:
    tiles = tuple(BRAZIER if cell in braziers else FLOOR for cell in range(COLUMNS * ROWS))
    return Room(tiles, braziers, (), (), None, {})


def launched(x: int, y: int, dx: int, dy: int) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    set_word(ram, WISP_X, x)
    set_word(ram, WISP_Y, y)
    set_heading(ram, dx, dy)
    ram[WISP_FLYING], ram[WISP_LIFE] = 1, FLIGHT_FRAMES * 2
    return ram


def on_screen_box(ram: bytearray) -> bool:
    x, y = wisp_center(ram)
    return on_screen(x - WISP_HALF, y - WISP_HALF) and on_screen(x + WISP_HALF - 1, y + WISP_HALF - 1)


@pytest.mark.parametrize("dx, dy", HEADINGS)
def test_the_wisp_bounces_off_every_screen_edge_of_an_open_room(dx: int, dy: int) -> None:
    room = open_room(())
    ram = launched(MIDDLE_X, MIDDLE_Y, dx, dy)
    headings = set[tuple[int, int]]()
    for _ in range(FLIGHT_FRAMES):
        update_wisp(ram, room)
        assert on_screen_box(ram)
        headings.add(heading(ram))
    assert len(headings) > 1


def test_the_screen_edge_never_reads_a_tile_from_the_other_side() -> None:
    wrapped = cell_at(ROOM_WIDTH - 1, (WRAPPED_ROW - 1) * TILE)
    room = open_room((wrapped,))
    ram = launched(WISP_HALF + 1, WRAPPED_ROW * TILE + TILE // 2, -1, 0)
    for _ in range(FLIGHT_FRAMES // 4):
        update_wisp(ram, room)
    assert heading(ram) == (1, 0) and word(ram, LIT) == 0


def test_an_off_screen_point_has_no_cell() -> None:
    for x, y in ((-1, 0), (0, -1), (ROOM_WIDTH, 0), (0, ROOM_HEIGHT)):
        with pytest.raises(ValueError, match="off the screen"):
            cell_at(x, y)

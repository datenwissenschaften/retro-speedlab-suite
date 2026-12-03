from retrospeedlab.games.cinderhook.codes import FRAYED, LANTERN
from retrospeedlab.games.cinderhook.layout import STAGE_CLOCK, STRAIN, STRAIN_SLOTS
from retrospeedlab.games.cinderhook.terrain import HALF, Anchor, Course
from retrospeedlab.games.cinderhook.tuning import FRAY_FRAMES, TILE
from retrospeedlab.games.shared.ram import Memory, word


def sway(clock: int, period: int, reach: int) -> int:
    half = period // 2
    moment = clock % period
    climb = moment if moment < half else period - moment
    return (2 * climb - half) * reach // half


def anchor_point(anchor: Anchor, clock: int) -> tuple[int, int]:
    x, y = anchor.x * TILE + HALF, anchor.y * TILE + HALF
    if anchor.kind != LANTERN:
        return x, y
    return x + sway(clock, anchor.period, anchor.sway_x), y + sway(clock, anchor.period, anchor.sway_y)


def point_of(ram: Memory, course: Course, index: int) -> tuple[int, int]:
    return anchor_point(course.anchors[index], word(ram, STAGE_CLOCK))


def strain(ram: Memory, index: int) -> int:
    return ram[STRAIN + index]


def broken(ram: Memory, course: Course, index: int) -> bool:
    return course.anchors[index].kind == FRAYED and strain(ram, index) >= FRAY_FRAMES


def strain_anchor(ram: bytearray, course: Course, index: int) -> bool:
    if course.anchors[index].kind != FRAYED:
        return False
    ram[STRAIN + index] = min(FRAY_FRAMES, ram[STRAIN + index] + 1)
    return ram[STRAIN + index] >= FRAY_FRAMES


def mend_anchors(ram: bytearray) -> None:
    ram[STRAIN : STRAIN + STRAIN_SLOTS] = bytes(STRAIN_SLOTS)

from retrospeedlab.games.quilt_night.codes import FRAYED, SNIPPED, UNPICKED
from retrospeedlab.games.quilt_night.fliers import move_fliers, thread_hit
from retrospeedlab.games.quilt_night.layout import SAFE_TIMER, SEWN, STITCHING
from retrospeedlab.games.quilt_night.needle import frayed, needle_spot, update_needle
from retrospeedlab.games.quilt_night.snips import move_snips, snipped
from retrospeedlab.games.quilt_night.stage import current_quilt, goal_cells
from retrospeedlab.games.quilt_night.stitch import pixels, stitch_points
from retrospeedlab.games.quilt_night.transitions import finish_quilt, mishap
from retrospeedlab.games.quilt_night.tuning import THREAD_REACH
from retrospeedlab.games.shared.ram import Memory, word


def thread(ram: Memory) -> list[tuple[int, int]]:
    return [pixels(point) for point in stitch_points(ram)] + [needle_spot(ram)]


def hazard(ram: Memory) -> int:
    if ram[STITCHING] and thread_hit(ram, thread(ram), THREAD_REACH):
        return UNPICKED
    if not ram[SAFE_TIMER] and snipped(ram):
        return SNIPPED
    if frayed(ram):
        return FRAYED
    return 0


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    quilt = current_quilt(ram)
    update_needle(ram, held, quilt.spool)
    if word(ram, SEWN) >= goal_cells(quilt):
        finish_quilt(ram)
        return
    move_fliers(ram)
    move_snips(ram, quilt.snip_speed)
    cause = hazard(ram)
    if cause:
        mishap(ram, cause)

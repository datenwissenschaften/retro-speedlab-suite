from retrospeedlab.games.milkhop.codes import DRIFTED, DUST, LOST, SPLASH, SPLASHED, SPRAY, SQUASH, SQUASHED, WET
from retrospeedlab.games.milkhop.effects import burst_at, shake, signal
from retrospeedlab.games.milkhop.girl import girl_px, update_girl
from retrospeedlab.games.milkhop.lanes import District
from retrospeedlab.games.milkhop.layout import AIRBORNE, DEATH, GIRL_ROW, LIVES, MISHAPS
from retrospeedlab.games.milkhop.stage import current_district, order_column, order_row
from retrospeedlab.games.milkhop.traffic import footing, hits
from retrospeedlab.games.milkhop.transitions import deliver, switch
from retrospeedlab.games.milkhop.tuning import COUNT_LIMIT, DRIFT_MARGIN, LOST_FRAMES, RIGHT_EDGE, SHAKE_FRAMES, TILE
from retrospeedlab.games.shared.ram import set_word, word


def danger(ram: bytearray, district: District) -> int:
    row, x = ram[GIRL_ROW], girl_px(ram)
    if district.lanes[row].kind not in WET:
        return SQUASHED if hits(ram, district, row, x) else 0
    if not footing(ram, district, row, x):
        return SPLASHED
    return 0 if -DRIFT_MARGIN <= x <= RIGHT_EDGE + DRIFT_MARGIN else DRIFTED


def mishap(ram: bytearray, cause: int) -> None:
    ram[LIVES], ram[DEATH] = max(0, ram[LIVES] - 1), cause
    set_word(ram, MISHAPS, min(COUNT_LIMIT, word(ram, MISHAPS) + 1))
    x, row = girl_px(ram), ram[GIRL_ROW]
    if cause == SQUASHED:
        burst_at(ram, x, row, DUST, 12)
        shake(ram, SHAKE_FRAMES)
        signal(ram, SQUASH)
    else:
        burst_at(ram, x, row, SPRAY, 16)
        signal(ram, SPLASH)
    switch(ram, LOST, LOST_FRAMES)


def at_door(ram: bytearray) -> bool:
    return ram[GIRL_ROW] == order_row(ram) and girl_px(ram) == order_column(ram) * TILE


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    district = current_district(ram)
    update_girl(ram, district, held, pressed)
    if ram[AIRBORNE]:
        return
    cause = danger(ram, district)
    if cause:
        mishap(ram, cause)
    elif at_door(ram):
        deliver(ram)

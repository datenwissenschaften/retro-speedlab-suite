from retrospeedlab.games.shared.ram import Memory, set_triple, triple, word
from retrospeedlab.games.sumspire.boss import spawn_king, update_boss
from retrospeedlab.games.sumspire.codes import DOOR, ENTER, MINION, PLAY, WARDEN
from retrospeedlab.games.sumspire.effects import signal
from retrospeedlab.games.sumspire.feast import power_of, resolve_contacts
from retrospeedlab.games.sumspire.floors import TOWERS, Floor, Tower
from retrospeedlab.games.sumspire.foes import living, move_foe, spawn_foes
from retrospeedlab.games.sumspire.glub import LEFT_FACING, Glub, load_glub, store_glub
from retrospeedlab.games.sumspire.hero import fitted, size_for, update_hero
from retrospeedlab.games.sumspire.layout import (
    DOOR_OPEN,
    EATEN,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    FLOOR,
    FLOOR_POWER,
    FLOOR_STATE,
    FLOOR_STATE_END,
    FOE_KIND,
    HEALTH,
    HERO_STATE,
    HERO_STATE_END,
    KING_STATE_END,
    KING_STATE_START,
    LEVEL,
    MODE,
    MODE_TIMER,
    POWER,
    SHOWN_POWER,
)
from retrospeedlab.games.sumspire.motion import fall, move_horizontally, move_vertically, settle, steer
from retrospeedlab.games.sumspire.spires import endless_tower
from retrospeedlab.games.sumspire.tuning import BODY_SIZES, COLUMNS, DOOR_FRAMES, MAX_HEALTH, TILE

ROLL_DIVISOR = 5
FRESH_SPANS = ((FLOOR_STATE, FLOOR_STATE_END), (KING_STATE_START, KING_STATE_END), (HERO_STATE, HERO_STATE_END))


def tower_of(ram: Memory) -> Tower:
    if ram[ENDLESS]:
        return endless_tower(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED))
    if ram[LEVEL] >= len(TOWERS):
        raise ValueError(f"Tower {ram[LEVEL]} does not exist; Sumspire has {len(TOWERS)} towers")
    return TOWERS[ram[LEVEL]]


def floor_of(ram: Memory) -> Floor:
    floors = tower_of(ram).floors
    if ram[FLOOR] >= len(floors):
        raise ValueError(f"Floor {ram[FLOOR]} does not exist in a tower of {len(floors)} floors")
    return floors[ram[FLOOR]]


def placed_glub(floor: Floor, size: int) -> Glub:
    width, height = BODY_SIZES[size]
    column, row = floor.start
    facing = LEFT_FACING if column >= COLUMNS // 2 else 0
    glub = Glub(
        x=0,
        y=0,
        vx=0,
        vy=0,
        grounded=1,
        facing=facing,
        lunge_timer=0,
        lunge_ready=1,
        invulnerable=0,
        jump_buffer=0,
        coyote=0,
        size=size,
        gulp=0,
        ground_frames=0,
        sprung=0,
    )
    left = max(TILE, min((COLUMNS - 1) * TILE - width, column * TILE + TILE // 2 - width // 2))
    glub.place(left, (row + 1) * TILE - height)
    return glub


def enter_floor(ram: bytearray) -> None:
    tower, floor = tower_of(ram), floor_of(ram)
    for first, end in FRESH_SPANS:
        ram[first:end] = bytes(end - first)
    spawn_foes(ram, floor)
    spawn_king(ram, floor)
    ram[DOOR_OPEN] = int(all(kind != WARDEN for kind, _, _, _ in floor.foes))
    ram[EATEN], ram[HEALTH] = 0, MAX_HEALTH
    power = triple(ram, FLOOR_POWER)
    set_triple(ram, POWER, power)
    set_triple(ram, SHOWN_POWER, power)
    glub = placed_glub(floor, size_for(tower, power))
    spot = fitted(ram, floor, glub, glub.size)
    if spot is None:
        raise ValueError(f"{floor.label} has no room for Glub at its start")
    glub.place(*spot)
    store_glub(ram, glub)


def begin_floor(ram: bytearray) -> None:
    set_triple(ram, FLOOR_POWER, power_of(ram))
    enter_floor(ram)


def begin_tower(ram: bytearray) -> None:
    ram[FLOOR] = 0
    set_triple(ram, POWER, tower_of(ram).start_power)
    begin_floor(ram)


def at_door(ram: bytearray, floor: Floor, glub: Glub) -> bool:
    if floor.door is None or not ram[DOOR_OPEN]:
        return False
    column, row = floor.door
    return column * TILE <= glub.center_x < (column + 1) * TILE and (row - 1) * TILE <= glub.bottom < (row + 1) * TILE


def roll_power(ram: bytearray) -> None:
    shown, power = triple(ram, SHOWN_POWER), power_of(ram)
    rolled = shown + (power - shown + ROLL_DIVISOR - 1) // ROLL_DIVISOR
    set_triple(ram, SHOWN_POWER, power if shown > power else rolled)


def update_world(ram: bytearray, held: int, pressed: int) -> None:
    tower, floor = tower_of(ram), floor_of(ram)
    glub = load_glub(ram)
    update_hero(ram, floor, tower, glub, held, pressed)
    if ram[MODE] == PLAY:
        for base in living(ram):
            if ram[base + FOE_KIND] != MINION:
                move_foe(ram, floor, base)
        resolve_contacts(ram, glub)
    if ram[MODE] == PLAY:
        update_boss(ram, floor, glub)
    if ram[MODE] == PLAY and at_door(ram, floor, glub):
        ram[MODE], ram[MODE_TIMER] = DOOR, DOOR_FRAMES
        signal(ram, ENTER)
    store_glub(ram, glub)
    roll_power(ram)


def coast(ram: bytearray) -> None:
    floor = floor_of(ram)
    glub = load_glub(ram)
    steer(glub, 0)
    fall(glub, False)
    move_horizontally(ram, floor, glub)
    move_vertically(ram, floor, glub)
    settle(ram, floor, glub)
    store_glub(ram, glub)
    roll_power(ram)

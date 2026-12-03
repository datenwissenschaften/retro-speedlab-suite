from retrospeedlab.games.caromfist.body import active_foes, camera, hero_spot
from retrospeedlab.games.caromfist.boss import wake_boss
from retrospeedlab.games.caromfist.cargo import load_cargo
from retrospeedlab.games.caromfist.codes import KIND_LETTERS, LOCK_BANNER, LOCKED, MUSIC
from retrospeedlab.games.caromfist.crowd import spawn_foe
from retrospeedlab.games.caromfist.effects import banner, signal
from retrospeedlab.games.caromfist.layout import CAMERA, DEFEATED, ENGAGED, QUEUE_NEXT, SPAWN_TIMER, STREET
from retrospeedlab.games.caromfist.stage import at_boss, current_lock
from retrospeedlab.games.caromfist.transitions import lock_cleared
from retrospeedlab.games.caromfist.tuning import FOLLOW, LOCK_SPACING, SPAWN_GAP
from retrospeedlab.games.shared.ram import Memory, set_word, word

STREET_MASK = 0xFFFF


def engage(ram: bytearray) -> None:
    ram[ENGAGED], ram[QUEUE_NEXT], ram[SPAWN_TIMER], ram[DEFEATED] = 1, 0, 0, 0
    load_cargo(ram, current_lock(ram).cargo)
    if at_boss(ram):
        wake_boss(ram)
        signal(ram, MUSIC)
    banner(ram, LOCK_BANNER, 0)
    signal(ram, LOCKED)


def follow(ram: bytearray) -> None:
    if ram[ENGAGED]:
        return
    target = min(LOCK_SPACING, hero_spot(ram)[0] - FOLLOW)
    shift = target - camera(ram)
    if shift > 0:
        set_word(ram, CAMERA, target)
        set_word(ram, STREET, (word(ram, STREET) + shift) & STREET_MASK)
    if camera(ram) >= LOCK_SPACING:
        engage(ram)


def foes_left(ram: Memory) -> int:
    return max(0, len(current_lock(ram).crew) - ram[QUEUE_NEXT]) + len(active_foes(ram))


def spawn_next(ram: bytearray) -> None:
    ram[SPAWN_TIMER] = max(0, ram[SPAWN_TIMER] - 1)
    lock = current_lock(ram)
    if ram[SPAWN_TIMER] or ram[QUEUE_NEXT] >= len(lock.crew) or len(active_foes(ram)) >= lock.cap:
        return
    if spawn_foe(ram, KIND_LETTERS[lock.crew[ram[QUEUE_NEXT]]], ram[QUEUE_NEXT] % 2 == 1):
        ram[QUEUE_NEXT] += 1
        ram[SPAWN_TIMER] = SPAWN_GAP


def update_lock(ram: bytearray) -> None:
    if not ram[ENGAGED]:
        return
    spawn_next(ram)
    if not at_boss(ram) and not foes_left(ram):
        lock_cleared(ram)

from retrospeedlab.games.zenith_rush.boss import boss_box, hurt_boss
from retrospeedlab.games.zenith_rush.bullets import ring
from retrospeedlab.games.zenith_rush.codes import (
    BLAST,
    BOOM,
    CRACK,
    HAULER,
    HIT,
    KILL,
    MINE,
    PELLET,
    SHOCKWAVE,
    TINK,
    TINK_MARK,
)
from retrospeedlab.games.zenith_rush.effects import chain, popup, shake, signal, spark
from retrospeedlab.games.zenith_rush.foes import FOE_BASES, KINDS, foe_x, foe_y, remove_foe
from retrospeedlab.games.zenith_rush.layout import CHAIN, FOE_FLASH, FOE_HP, FOE_KIND
from retrospeedlab.games.zenith_rush.tuning import (
    BLAST_BOSS_DAMAGE,
    BLAST_DAMAGE,
    BLAST_RADIUS,
    CHAIN_LIMIT,
    SHAKE_KILL,
    SHAKE_PARRY,
    SUB,
)

HIT_FLASH = 4
ANNOUNCE_ALL = 10
ANNOUNCE_EVERY = 5
SHOT_LINKS = 1
CRACK_LINKS = 1
MINE_SHARDS = 4
SHARD_TILT = 8
SHARD_SPEED = 16


def blast(ram: bytearray, x: int, y: int) -> None:
    spark(ram, x, y, SHOCKWAVE)
    signal(ram, BLAST)
    ring(ram, PELLET, x * SUB, y * SUB, MINE_SHARDS, SHARD_TILT, SHARD_SPEED)
    for base in FOE_BASES:
        kind = ram[base + FOE_KIND]
        if kind and KINDS[kind].target and abs(foe_x(ram, base) - x) + abs(foe_y(ram, base) - y) < BLAST_RADIUS:
            damage_foe(ram, base, BLAST_DAMAGE, True)
    box = boss_box(ram)
    if box is not None and abs(box[0] - x) < BLAST_RADIUS + box[2] and abs(box[1] - y) < BLAST_RADIUS + box[3]:
        hurt_boss(ram, BLAST_BOSS_DAMAGE)


def worth_announcing(links: int) -> bool:
    return links < CHAIN_LIMIT and (links <= ANNOUNCE_ALL or links % ANNOUNCE_EVERY == 0)


def destroy_foe(ram: bytearray, base: int, links: int) -> None:
    kind, x, y = ram[base + FOE_KIND], foe_x(ram, base), foe_y(ram, base)
    remove_foe(ram, base)
    spark(ram, x, y, BOOM)
    shake(ram, SHAKE_KILL * (1 + (kind == HAULER)))
    signal(ram, KILL)
    chain(ram, x, y, KINDS[kind].score, links)
    if worth_announcing(ram[CHAIN]):
        popup(ram, x, y, ram[CHAIN])
    if kind == MINE:
        blast(ram, x, y)


def damage_foe(ram: bytearray, base: int, damage: int, piercing: bool) -> bool:
    if KINDS[ram[base + FOE_KIND]].armored and not piercing:
        spark(ram, foe_x(ram, base), foe_y(ram, base) + 6, TINK_MARK)
        signal(ram, TINK)
        return False
    if ram[base + FOE_HP] <= damage:
        destroy_foe(ram, base, SHOT_LINKS)
        return True
    ram[base + FOE_HP] -= damage
    ram[base + FOE_FLASH] = HIT_FLASH
    signal(ram, HIT)
    return False


def crack_foe(ram: bytearray, base: int, damage: int) -> None:
    shake(ram, SHAKE_PARRY)
    signal(ram, CRACK)
    if damage_foe(ram, base, damage, True):
        chain(ram, foe_x(ram, base), foe_y(ram, base), 0, CRACK_LINKS)

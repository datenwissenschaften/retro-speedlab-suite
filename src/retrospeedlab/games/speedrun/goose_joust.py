from dataclasses import dataclass
from string import capwords
from typing import ClassVar

from retrospeedlab.games.goose_joust.arenas import ARENA_NAMES, ARENAS, LAST_ARENA
from retrospeedlab.games.goose_joust.body import wrapped
from retrospeedlab.games.goose_joust.codes import CLEAR, GONE, HATCHING, KEEP, PLAY, STORY, TITLE, TUMBLE, WON
from retrospeedlab.games.goose_joust.layout import (
    ARENA,
    BODY_GROUND,
    BODY_X,
    BODY_Y,
    BOSS,
    BOSS_HP,
    EGG_KIND,
    EGG_SIZE,
    EGG_SLOTS,
    EGGS,
    ENDLESS,
    HERO,
    LIVES,
    MODE,
    RIVAL_SIZE,
    RIVAL_SLOTS,
    RIVAL_STATE,
    RIVALS,
    SCORE,
    SETTLED,
    TOTAL_EGGS,
    TOTAL_UNSEATED,
)
from retrospeedlab.games.goose_joust.queen import QUEEN_HP
from retrospeedlab.games.goose_joust.tuning import SUB
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 6
SETTLE_PROGRESS = 512
EGG_PROGRESS = 192
QUEEN_PROGRESS = 1024
CLEAR_PROGRESS = 65536
NEAR = 64
ABOVE = 16

ACTIONS: dict[str, Press] = {
    "glide right": held("RIGHT", FRAMES_PER_DECISION),
    "glide left": held("LEFT", FRAMES_PER_DECISION),
    "glide": held("", FRAMES_PER_DECISION),
    "flap right": tapped("A", "RIGHT", FRAMES_PER_DECISION),
    "flap left": tapped("A", "LEFT", FRAMES_PER_DECISION),
    "flap": tapped("A", "", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def pair(values: list[int], offset: int) -> int:
    return values[offset] | values[offset + 1] << 8


def place_of(block: list[int], offset: int) -> tuple[int, int]:
    return pair(block, offset + BODY_X) // SUB, pair(block, offset + BODY_Y) // SUB


def riders_in(rivals: list[int]) -> list[tuple[int, int]]:
    offsets = range(0, RIVAL_SLOTS * RIVAL_SIZE, RIVAL_SIZE)
    return [place_of(rivals, offset) for offset in offsets if rivals[offset + RIVAL_STATE] not in (GONE, HATCHING)]


def eggs_in(eggs: list[int]) -> list[tuple[int, int]]:
    offsets = range(0, EGG_SLOTS * EGG_SIZE, EGG_SIZE)
    return [place_of(eggs, offset) for offset in offsets if eggs[offset + EGG_KIND]]


@dataclass(frozen=True)
class GooseJoustRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "arena": Shown("Arena", True),
        "lives": Shown("Lives", False),
        "score": Shown("Score", False),
        "unseated": Shown("Unseated", False),
        "eggs": Shown("Eggs", False),
        "queen": Shown("Queen", False),
    }
    mode: int = ram(MODE)
    arena: int = ram(ARENA)
    endless: int = ram(ENDLESS)
    lives: int = ram(LIVES)
    settled: int = ram(SETTLED)
    boss_hp: int = ram(BOSS_HP)
    score: list[int] = ram_array(SCORE, 3)
    unseated: list[int] = ram_array(TOTAL_UNSEATED, 2)
    gathered: list[int] = ram_array(TOTAL_EGGS, 2)
    hero: list[int] = ram_array(HERO, RIVAL_SIZE)
    queen: list[int] = ram_array(BOSS, RIVAL_SIZE)
    rivals: list[int] = ram_array(RIVALS, RIVAL_SLOTS * RIVAL_SIZE)
    eggs: list[int] = ram_array(EGGS, EGG_SLOTS * EGG_SIZE)

    def campaign(self) -> bool:
        return not self.endless and self.arena <= LAST_ARENA

    def queen_dealt(self) -> int:
        return QUEEN_HP - min(self.boss_hp, QUEEN_HP)

    def target(self) -> tuple[int, int] | None:
        if ARENAS[self.arena].piece == KEEP and self.boss_hp:
            x, y = place_of(self.queen, 0)
            return x, y - ABOVE
        eggs = eggs_in(self.eggs)
        if eggs:
            return eggs[0]
        riders = riders_in(self.rivals)
        return (riders[0][0], riders[0][1] - ABOVE) if riders else None

    def approach(self) -> int:
        target = self.target()
        if target is None:
            return 0
        x, y = place_of(self.hero, 0)
        return max(0, NEAR - abs(wrapped(target[0] - x)) - abs(target[1] - y))

    def progress(self) -> int:
        if not self.campaign():
            return 0
        if self.mode == CLEAR or self.finished():
            return CLEAR_PROGRESS
        if self.mode != PLAY:
            return 0
        if ARENAS[self.arena].piece == KEEP:
            return self.queen_dealt() * QUEEN_PROGRESS + self.approach()
        return self.settled * SETTLE_PROGRESS + len(eggs_in(self.eggs)) * EGG_PROGRESS + self.approach()

    def describe(self) -> dict[str, int]:
        return {
            "arena": self.arena,
            "lives": self.lives,
            "score": self.score[0] | self.score[1] << 8 | self.score[2] << 16,
            "unseated": pair(self.unseated, 0),
            "eggs": pair(self.gathered, 0),
            "queen": self.boss_hp if self.campaign() and ARENAS[self.arena].piece == KEEP else 0,
        }

    def position(self) -> Position | None:
        if not self.campaign() or self.mode != PLAY:
            return None
        x, y = place_of(self.hero, 0)
        return Position(self.arena, x, y, 0, not self.hero[BODY_GROUND])

    def remaining_lives(self) -> int:
        return self.lives

    def level(self) -> int:
        return self.arena

    def dynamics(self) -> tuple[int, ...]:
        return self.hero[BODY_GROUND], len(riders_in(self.rivals)), len(eggs_in(self.eggs)), self.boss_hp

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == TUMBLE

    def finished(self) -> bool:
        return self.mode in WON


class SwanKeep(Stage[GooseJoustRam]):
    goal = "Unseat the Swan Queen"
    number = 5
    following = None


class TheFloodgate(Stage[GooseJoustRam]):
    goal = "Unseat the cormorants"
    number = 4
    following = SwanKeep


class ChimneyRow(Stage[GooseJoustRam]):
    goal = "Unseat the crows"
    number = 3
    following = TheFloodgate


class WindmillHill(Stage[GooseJoustRam]):
    goal = "Unseat the pigeons"
    number = 2
    following = ChimneyRow


class TheBelfry(Stage[GooseJoustRam]):
    goal = "Unseat the jackdaws"
    number = 1
    following = WindmillHill


class TheMillpond(Stage[GooseJoustRam]):
    goal = "Unseat the drakes"
    number = 0
    following = TheBelfry


class GooseJoustMenu(Menu[GooseJoustRam]):
    first_stage = TheMillpond


STAGE_CLASSES = (TheMillpond, TheBelfry, WindmillHill, ChimneyRow, TheFloodgate, SwanKeep)


class Wrapper(StateMachineGymWrapper[GooseJoustRam]):
    start_state_cls = GooseJoustMenu
    state_classes = (GooseJoustMenu, *STAGE_CLASSES)
    ram_info_cls = GooseJoustRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(name), (stage,)) for name, stage in zip(ARENA_NAMES, STAGE_CLASSES, strict=True))

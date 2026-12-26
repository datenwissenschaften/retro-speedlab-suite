from dataclasses import dataclass
from string import capwords
from typing import ClassVar

from retrospeedlab.games.hailward.codes import CLEAR, INTRO, LOST, PLAY, STORY, TITLE, WON
from retrospeedlab.games.hailward.crown import PHASE_WORTH
from retrospeedlab.games.hailward.layout import (
    AIM,
    BOAT_KIND,
    BOAT_SINK,
    BOAT_SIZE,
    BOAT_SLOTS,
    BOAT_X,
    BOATS,
    CHARGE,
    CROWN_PHASE,
    ENDLESS,
    FLOE_HP,
    FLOE_LANE,
    FLOE_SIZE,
    FLOE_SLOTS,
    FLOES,
    FLOES_LEFT,
    FOCUS,
    HEART,
    HOME,
    ICICLE_HEALTH,
    LIGHT_MASK,
    MODE,
    WAVE,
)
from retrospeedlab.games.hailward.tuning import AIM_MIN, CROWN_PHASES, ENTRY_X, HEART_HP, ICICLE_HP, ICICLES, SUBPIXELS
from retrospeedlab.games.hailward.tuning import FLOE_HP as FULL_FLOE_HP
from retrospeedlab.games.hailward.waves import WAVES, Wave
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
BOAT_PROGRESS = 256
LIGHT_PROGRESS = 128
CROWN_PROGRESS = 4
FLOE_SHARE = 4
AIM_BUCKET = 16
DISTANCE_BUCKET = 4
CROWN_BUCKET = 16
PLAY_MODES = frozenset({INTRO, PLAY, CLEAR})
SWINGS = {"": "", " up": "UP", " down": "DOWN"}

ACTIONS: dict[str, Press] = {
    **{f"sweep{name}": held(turn, FRAMES_PER_DECISION) for name, turn in SWINGS.items()},
    **{f"focus{name}": held(f"A+{turn}" if turn else "A", FRAMES_PER_DECISION) for name, turn in SWINGS.items()},
    "flash": tapped("B", "", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def pair(values: list[int]) -> int:
    return values[0] | values[1] << 8


def signed_pair(values: list[int]) -> int:
    value = pair(values)
    return value - 0x10000 if value & 0x8000 else value


@dataclass(frozen=True)
class HailwardRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "wave": Shown("Squall", True),
        "home": Shown("Boats home", False),
        "lights": Shown("Village lights", False),
        "charge": Shown("Flash charge", False),
        "crown": Shown("Crown melted", False),
    }
    mode: int = ram(MODE)
    wave: int = ram(WAVE)
    endless: int = ram(ENDLESS)
    home: int = ram(HOME)
    light_mask: int = ram(LIGHT_MASK)
    focus: int = ram(FOCUS)
    charge: int = ram(CHARGE)
    phase: int = ram(CROWN_PHASE)
    floes_left: int = ram(FLOES_LEFT)
    aim: list[int] = ram_array(AIM, 2)
    heart: list[int] = ram_array(HEART, 2)
    icicles: list[int] = ram_array(ICICLE_HEALTH, ICICLES)
    boats: list[int] = ram_array(BOATS, BOAT_SLOTS * BOAT_SIZE)
    floes: list[int] = ram_array(FLOES, FLOE_SLOTS * FLOE_SIZE)

    def plan(self) -> Wave | None:
        if self.endless or self.mode not in PLAY_MODES or self.wave >= len(WAVES):
            return None
        return WAVES[self.wave]

    def lights(self) -> int:
        return self.light_mask.bit_count()

    def crown_melted(self) -> int:
        icicles = sum(ICICLE_HP - min(ICICLE_HP, health) for health in self.icicles)
        phase = min(self.phase, CROWN_PHASES - 1)
        return phase * PHASE_WORTH + icicles + HEART_HP - min(HEART_HP, pair(self.heart))

    def sailed(self) -> int:
        bases = range(0, BOAT_SLOTS * BOAT_SIZE, BOAT_SIZE)
        return sum(
            max(0, ENTRY_X - pair(self.boats[base + BOAT_X : base + BOAT_X + 2]) // SUBPIXELS)
            for base in bases
            if self.boats[base + BOAT_KIND] and not self.boats[base + BOAT_SINK]
        )

    def ice_melted(self, plan: Wave) -> int:
        bases = range(0, FLOE_SLOTS * FLOE_SIZE, FLOE_SIZE)
        active = [base for base in bases if self.floes[base + FLOE_LANE]]
        broken = max(0, plan.piece.floes - min(self.floes_left, plan.piece.floes) - len(active))
        left = sum(min(FULL_FLOE_HP, pair(self.floes[base + FLOE_HP : base + FLOE_HP + 2])) for base in active)
        return (broken + len(active)) * FULL_FLOE_HP - left

    def progress(self) -> int:
        plan = self.plan()
        if plan is None:
            return 0
        lights = self.lights() * LIGHT_PROGRESS
        if plan.piece.crown:
            return self.crown_melted() * CROWN_PROGRESS + lights
        boats = min(self.home, plan.fleet.quota) * BOAT_PROGRESS + self.sailed()
        return boats + self.ice_melted(plan) // FLOE_SHARE + lights

    def describe(self) -> dict[str, int]:
        return {
            "wave": self.wave,
            "home": self.home,
            "lights": self.lights(),
            "charge": self.charge,
            "crown": self.crown_melted() if self.plan() is not None and WAVES[self.wave].piece.crown else 0,
        }

    def position(self) -> Position | None:
        plan = self.plan()
        if plan is None or self.failed():
            return None
        x = (signed_pair(self.aim) - AIM_MIN) // AIM_BUCKET
        y = self.crown_melted() // CROWN_BUCKET if plan.piece.crown else self.sailed() // DISTANCE_BUCKET
        return Position(self.wave, x, y, self.charge, self.focus > 0)

    def dynamics(self) -> tuple[int, ...]:
        plan = self.plan()
        if plan is None:
            return ()
        return (min(self.phase, CROWN_PHASES - 1) if plan.piece.crown else self.home), self.lights()

    def level(self) -> int:
        return self.wave

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == LOST

    def finished(self) -> bool:
        return self.mode in WON


class HailcrownNight(Stage[HailwardRam]):
    goal = "Melt the Hailcrown's heart"
    number = 6
    following = None


class ThunderShelfNight(Stage[HailwardRam]):
    goal = "Bring the boats home under Thunder Shelf"
    number = 5
    following = HailcrownNight


class FloeGateNight(Stage[HailwardRam]):
    goal = "Melt a way through Floe Gate"
    number = 4
    following = ThunderShelfNight


class MurkSoundNight(Stage[HailwardRam]):
    goal = "Light the boats through Murk Sound"
    number = 3
    following = FloeGateNight


class SaltcombeNight(Stage[HailwardRam]):
    goal = "Bring Saltcombe's boats in"
    number = 2
    following = MurkSoundNight


class NeedlesNight(Stage[HailwardRam]):
    goal = "Guide the boats past the Needles"
    number = 1
    following = SaltcombeNight


class GullhavenNight(Stage[HailwardRam]):
    goal = "Bring the Gullhaven herring boats home"
    number = 0
    following = NeedlesNight


class HailwardMenu(Menu[HailwardRam]):
    first_stage = GullhavenNight


STAGE_CLASSES = (
    GullhavenNight,
    NeedlesNight,
    SaltcombeNight,
    MurkSoundNight,
    FloeGateNight,
    ThunderShelfNight,
    HailcrownNight,
)
LEVEL_NAMES = tuple(capwords(wave.name) for wave in WAVES)


class Wrapper(StateMachineGymWrapper[HailwardRam]):
    start_state_cls = HailwardMenu
    state_classes = (HailwardMenu, *STAGE_CLASSES)
    ram_info_cls = HailwardRam
    action_table = ACTION_TABLE
    levels = tuple((name, (stage,)) for name, stage in zip(LEVEL_NAMES, STAGE_CLASSES, strict=True))

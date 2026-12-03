from functools import partial

from retrospeedlab.games.blinkwisp.body import hero_center
from retrospeedlab.games.blinkwisp.chambers import EXIT_COLUMN, MIDDLE
from retrospeedlab.games.blinkwisp.codes import OVER, PLAY
from retrospeedlab.games.blinkwisp.endless_run import cleared
from retrospeedlab.games.blinkwisp.grid import cell_center, current_room
from retrospeedlab.games.blinkwisp.layout import GATE_OPEN, LIT, MODE, WISP_COOLDOWN, WISP_FLYING, WISP_X
from retrospeedlab.games.blinkwisp.moths import living, moth_center
from retrospeedlab.games.blinkwisp.tuning import COLUMNS, ROOM_WIDTH
from retrospeedlab.games.shared.ram import word
from tests.games.blinkwisp.pilot import Pilot, heading
from tests.games.blinkwisp.rover import aim, clear_line, crossing, fire_stand, region, route, toward, unlit

EXIT_CELL = MIDDLE * COLUMNS + EXIT_COLUMN - 1
WALK_LIMIT = 90
READY_LIMIT = 60
FLIGHT_LIMIT = 200
LEAVE_LIMIT = 60
NEAR = 56
IDLE_FRAMES = 20
IDLE_LIMIT = 40
LEVEL_FRAMES = 9000
NO_BLINK = ROOM_WIDTH * 4


def distance(source: tuple[int, int], goal: tuple[int, int]) -> int:
    return max(abs(goal[0] - source[0]), abs(goal[1] - source[1]))


class Explorer:
    def __init__(self, pilot: Pilot) -> None:
        self.pilot = pilot
        self.ram = pilot.ram

    def playing(self) -> bool:
        return self.ram[MODE] == PLAY

    def walk_to(self, cell: int) -> bool:
        x, y = cell_center(cell)
        for _ in range(WALK_LIMIT):
            hero_x, hero_y = hero_center(self.ram)
            names = "+".join(
                name for name in (heading(x - hero_x, "RIGHT", "LEFT"), heading(y - hero_y, "DOWN", "UP")) if name
            )
            if not self.playing() or not names:
                return self.playing()
            self.pilot.press(names, 1)
        return False

    def travel(self, reach: dict[int, int], target: int) -> bool:
        return all(self.walk_to(cell) for cell in route(reach, target))

    def ready(self) -> bool:
        for _ in range(READY_LIMIT):
            if not self.ram[WISP_FLYING] and not self.ram[WISP_COOLDOWN]:
                return self.playing()
            self.pilot.press("", 1)
        return False

    def throw(self, direction: str) -> bool:
        if not self.ready():
            return False
        for names in (f"B+{direction}", "", "A", ""):
            self.pilot.press(names, 1)
        return True

    def follow(self, until_x: int) -> None:
        for _ in range(FLIGHT_LIMIT):
            if not self.ram[WISP_FLYING] or not self.playing():
                return
            if word(self.ram, WISP_X) >= until_x:
                self.pilot.tap("A")
                return
            self.pilot.press("", 1)

    def aimed(self, reach: dict[int, int], stand: int, direction: str, until_x: int) -> bool:
        if self.travel(reach, stand) and self.throw(direction):
            self.follow(until_x)
        return True

    def leave(self, reach: dict[int, int]) -> bool:
        if self.travel(reach, EXIT_CELL):
            for _ in range(LEAVE_LIMIT):
                if not self.playing():
                    break
                self.pilot.press("RIGHT", 1)
        return True

    def hunt(self, moth: tuple[int, int]) -> bool:
        if self.throw(toward(hero_center(self.ram), moth)):
            self.follow(NO_BLINK)
        return True

    def act(self) -> bool:
        room = current_room(self.ram)
        reach = region(self.ram, room)
        hero = hero_center(self.ram)
        moths = [
            moth
            for moth in sorted((moth_center(self.ram, base) for base in living(self.ram)), key=partial(distance, hero))
            if clear_line(self.ram, room, hero, moth)
        ]
        if moths and distance(hero, moths[0]) <= NEAR:
            return self.hunt(moths[0])
        for brazier in unlit(room, word(self.ram, LIT)):
            target = aim(self.ram, room, reach, brazier)
            if target is not None:
                return self.aimed(reach, *target, NO_BLINK)
        if self.ram[GATE_OPEN] and EXIT_CELL in reach:
            return self.leave(reach)
        passage = crossing(self.ram, room, reach)
        if passage is not None:
            return self.aimed(reach, passage[0], "RIGHT", cell_center(passage[1])[0])
        stand = fire_stand(self.ram, room, reach)
        if stand is not None:
            return self.aimed(reach, stand, "LEFT", NO_BLINK)
        return self.hunt(moths[0]) if moths else False

    def clear_level(self) -> None:
        start, first_frame, idle = cleared(self.ram), len(self.pilot.presses), 0
        while cleared(self.ram) == start:
            if self.ram[MODE] == OVER or len(self.pilot.presses) - first_frame > LEVEL_FRAMES or idle > IDLE_LIMIT:
                raise RuntimeError(f"Endless level {start} beat the explorer in mode {self.ram[MODE]}")
            if not self.playing() or not self.act():
                idle += self.playing()
                self.pilot.press("", IDLE_FRAMES if self.playing() else 1)

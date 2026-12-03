from retrospeedlab.games.cinderhook.endless_levels import endless_course
from retrospeedlab.games.cinderhook.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, STAGE
from retrospeedlab.games.cinderhook.stages import STAGES
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.shared.ram import Memory, word


def current_course(ram: Memory) -> Course:
    if ram[ENDLESS]:
        return endless_course(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED))
    return STAGES[ram[STAGE]]

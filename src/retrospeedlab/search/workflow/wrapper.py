from importlib import import_module

from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import RamInfo

GAME_WRAPPERS = "retrospeedlab.games.speedrun"
type WrapperClass = type[StateMachineGymWrapper[RamInfo]]


def game_wrapper(slug: str) -> WrapperClass:
    return import_module(f"{GAME_WRAPPERS}.{slug}").Wrapper

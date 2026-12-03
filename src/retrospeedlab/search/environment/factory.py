from retrospeedlab.engine.console import Console
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import RamInfo
from retrospeedlab.search.route.paths import route_path
from retrospeedlab.search.route.route_map import RouteMap
from retrospeedlab.search.settings import SearchConfig


def make_environment(
    wrapper_cls: type[StateMachineGymWrapper[RamInfo]], config: SearchConfig
) -> StateMachineGymWrapper[RamInfo]:
    console = Console(config.paths.collection, config.game.cartridge, False)
    listed = config.game.version
    if console.version != listed:
        raise RuntimeError(f"{config.game.cartridge} is version {console.version}, but the collection lists {listed}")
    return wrapper_cls(console, RouteMap(route_path(config)))

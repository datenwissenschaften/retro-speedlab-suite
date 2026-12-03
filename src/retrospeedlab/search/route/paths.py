from pathlib import Path

from retrospeedlab.search.settings import SearchConfig

ROUTE_FILE = "route.json"


def route_path(settings: SearchConfig) -> Path:
    return settings.paths.cache / ROUTE_FILE

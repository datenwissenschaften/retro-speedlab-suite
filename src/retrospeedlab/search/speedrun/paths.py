from pathlib import Path

from retrospeedlab.search.settings import SearchConfig

TAS_DIR = "tas"
PROGRESS_FILE = "progress.msgpack"
ARCHIVES_DIR = "archives"


def tas_dir(settings: SearchConfig) -> Path:
    return settings.paths.cache / TAS_DIR


def archives_dir(settings: SearchConfig) -> Path:
    return tas_dir(settings) / ARCHIVES_DIR

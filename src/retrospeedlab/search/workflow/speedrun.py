import threading
from pathlib import Path

from retrospeedlab.search.lab.run import publish_lab_run
from retrospeedlab.search.settings import SearchConfig, load_config
from retrospeedlab.search.speedrun.levels import speedrun_forever
from retrospeedlab.search.speedrun.live import LIVE_DIR
from retrospeedlab.search.speedrun.paths import tas_dir
from retrospeedlab.search.ui.relay import API_URL, LiveRelay, upload_key
from retrospeedlab.search.workflow.wrapper import WrapperClass

LAB_POLL_SECONDS = 10.0


def start_relay(settings: SearchConfig) -> None:
    if not settings.ui.enable:
        return
    live = tas_dir(settings) / LIVE_DIR
    LiveRelay(API_URL, upload_key(), settings.ui, live, settings.game.id).start()


def watch_lab(marker: Path, stopped: threading.Event) -> None:
    while not stopped.wait(LAB_POLL_SECONDS):
        publish_lab_run(marker)


def speedrun(wrapper: WrapperClass, config: Path) -> None:
    settings = load_config(config)
    start_relay(settings)
    marker = settings.paths.lab_run
    threading.Thread(target=watch_lab, args=(marker, threading.Event()), name="lab-status", daemon=True).start()
    speedrun_forever(wrapper, config)

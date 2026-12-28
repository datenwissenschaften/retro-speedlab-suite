import base64
import json
from collections.abc import Mapping
from dataclasses import asdict
from importlib import import_module
from typing import Any

from retrospeedlab.engine.ghost import NO_DEATHS, Attempt, Death, Deaths
from retrospeedlab.engine.player import Progress

PROGRESS_EVENT = "speedlab:progress"
RESTART_EVENT = "speedlab:restart"
PAUSE_EVENT = "speedlab:pause"
GHOST_EVENT = "speedlab:ghost"
DEATHS_EVENT = "speedlab:deaths"
ATTEMPT_EVENT = "speedlab:attempt"
MUSIC_EVENT = "speedlab:music"
UNLOCKED_KEY = "speedlab.unlocked.{slug}"
UNLOCKED = "1"
MUSIC_KEY = "speedlab.music"
MUSIC_MUTED = "off"


def death(spot: Any) -> Death:
    return Death(int(spot["area"]), int(spot["x"]), int(spot["y"]), str(spot["name"]))


class BrowserPage:
    def __init__(self) -> None:
        self.js = import_module("js")
        self.mouse = True
        self.restart = False
        self.pause = False
        self.inputs = b""
        self.shown = NO_DEATHS
        self.named: str | None = None
        proxy = import_module("pyodide.ffi").create_proxy
        handlers = {
            RESTART_EVENT: self.request_restart,
            PAUSE_EVENT: self.request_pause,
            GHOST_EVENT: self.show_ghost,
            DEATHS_EVENT: self.show_deaths,
            MUSIC_EVENT: self.name_take,
        }
        self.listeners = [proxy(handler) for handler in handlers.values()]
        for name, listener in zip(handlers, self.listeners, strict=True):
            self.js.window.addEventListener(name, listener)

    def request_restart(self, event: object) -> None:
        self.restart = True

    def request_pause(self, event: object) -> None:
        self.pause = True

    def detail(self, event: Any) -> Any:
        return json.loads(self.js.JSON.stringify(event.detail))

    def show_ghost(self, event: Any) -> None:
        self.inputs = base64.b64decode(str(self.detail(event)["inputs"]), validate=True)

    def show_deaths(self, event: Any) -> None:
        detail = self.detail(event)
        self.shown = Deaths(int(detail["level"]), tuple(death(spot) for spot in detail["deaths"]))

    def name_take(self, event: Any) -> None:
        self.named = str(self.detail(event)["take"])

    def take(self) -> str | None:
        return self.named

    def ghost(self) -> bytes:
        return self.inputs

    def deaths(self) -> Deaths:
        return self.shown

    def attempted(self, attempt: Attempt) -> None:
        self.dispatch(ATTEMPT_EVENT, asdict(attempt))

    def restart_requested(self) -> bool:
        requested, self.restart = self.restart, False
        return requested

    def pause_requested(self) -> bool:
        requested, self.pause = self.pause, False
        return requested

    def unlocked(self, slug: str) -> bool:
        return self.js.localStorage.getItem(UNLOCKED_KEY.format(slug=slug)) == UNLOCKED

    def unlock(self, slug: str) -> None:
        self.js.localStorage.setItem(UNLOCKED_KEY.format(slug=slug), UNLOCKED)

    def muted(self) -> bool:
        return self.js.localStorage.getItem(MUSIC_KEY) == MUSIC_MUTED

    def mute(self, muted: bool) -> None:
        if muted:
            self.js.localStorage.setItem(MUSIC_KEY, MUSIC_MUTED)
            return
        self.js.localStorage.removeItem(MUSIC_KEY)

    def announce(self, progress: Progress) -> None:
        detail = {
            "cartridge": progress.cartridge,
            "version": progress.version,
            "unlocked": progress.unlocked,
            "playing": progress.playing,
            "endless": progress.endless,
            "level": progress.level,
            "won": progress.won,
            "muted": progress.muted,
            "frames": len(progress.inputs),
            "inputs": base64.b64encode(progress.inputs).decode(),
        }
        self.dispatch(PROGRESS_EVENT, detail)

    def dispatch(self, name: str, detail: Mapping[str, object]) -> None:
        options = self.js.JSON.parse(json.dumps({"detail": detail}))
        self.js.window.dispatchEvent(self.js.CustomEvent.new(name, options))

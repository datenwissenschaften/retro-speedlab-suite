from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import pyxel

from retrospeedlab.engine.cartridge import (
    BUTTONS,
    FRAME_RATE,
    RAM_SIZE,
    SCREEN_WIDTH,
    Sound,
    load_cartridge,
    on_title,
    slug_of,
)
from retrospeedlab.engine.ghost import Attempt, Deaths, Ghost, Watch
from retrospeedlab.engine.music import Music
from retrospeedlab.engine.overlay import draw_overlay
from retrospeedlab.engine.pad import packed
from retrospeedlab.engine.stage import prepare, start_pyxel


@dataclass(slots=True, frozen=True)
class Control:
    keys: tuple[str, ...]
    pad: str
    buttons: tuple[int, ...]


@dataclass(slots=True, frozen=True)
class Progress:
    cartridge: str
    version: str
    unlocked: bool
    playing: bool
    endless: bool
    level: int
    won: bool
    muted: bool
    inputs: bytes


class Page(Protocol):
    mouse: bool

    def announce(self, progress: Progress) -> None: ...

    def restart_requested(self) -> bool: ...

    def pause_requested(self) -> bool: ...

    def unlocked(self, slug: str) -> bool: ...

    def unlock(self, slug: str) -> None: ...

    def ghost(self) -> bytes: ...

    def deaths(self) -> Deaths: ...

    def attempted(self, attempt: Attempt) -> None: ...

    def muted(self) -> bool: ...

    def mute(self, muted: bool) -> None: ...

    def take(self) -> str | None: ...


CONTROLS: dict[str, Control] = {
    "B": Control(
        ("Z", "Y", "J"),
        "B or X",
        (pyxel.KEY_Z, pyxel.KEY_Y, pyxel.KEY_J, pyxel.GAMEPAD1_BUTTON_B, pyxel.GAMEPAD1_BUTTON_X),
    ),
    "SELECT": Control(
        ("Shift", "C", "L"), "Select", (pyxel.KEY_SHIFT, pyxel.KEY_C, pyxel.KEY_L, pyxel.GAMEPAD1_BUTTON_BACK)
    ),
    "START": Control(("Enter",), "Start", (pyxel.KEY_RETURN, pyxel.GAMEPAD1_BUTTON_START)),
    "UP": Control(("Up", "W"), "Up", (pyxel.KEY_UP, pyxel.KEY_W, pyxel.GAMEPAD1_BUTTON_DPAD_UP)),
    "DOWN": Control(("Down", "S"), "Down", (pyxel.KEY_DOWN, pyxel.KEY_S, pyxel.GAMEPAD1_BUTTON_DPAD_DOWN)),
    "LEFT": Control(("Left", "A"), "Left", (pyxel.KEY_LEFT, pyxel.KEY_A, pyxel.GAMEPAD1_BUTTON_DPAD_LEFT)),
    "RIGHT": Control(("Right", "D"), "Right", (pyxel.KEY_RIGHT, pyxel.KEY_D, pyxel.GAMEPAD1_BUTTON_DPAD_RIGHT)),
    "A": Control(("X", "Space", "K"), "A", (pyxel.KEY_X, pyxel.KEY_SPACE, pyxel.KEY_K, pyxel.GAMEPAD1_BUTTON_A)),
}
MOVE_KEYS, MOVE_PAD = ("Arrows", "WASD"), "D-pad or stick"
PAUSE_KEY, PAUSE_LABEL = pyxel.KEY_P, "P"
RESTART_KEY, RESTART_LABEL = pyxel.KEY_R, "R"
MUTE_KEY, MUTE_LABEL = pyxel.KEY_M, "M"
MUSIC_OFF, MUSIC_ON = "MUSIC OFF - M TO TURN ON", "MUSIC ON"
NOTICE_FRAMES = round(FRAME_RATE)
STICK_DEADZONE = 16384
STICK: dict[str, tuple[int, int]] = {
    "UP": (pyxel.GAMEPAD1_AXIS_LEFTY, -1),
    "DOWN": (pyxel.GAMEPAD1_AXIS_LEFTY, 1),
    "LEFT": (pyxel.GAMEPAD1_AXIS_LEFTX, -1),
    "RIGHT": (pyxel.GAMEPAD1_AXIS_LEFTX, 1),
}
PAUSED = "PAUSED - P TO RESUME"
PAUSED_TOP, PAUSED_HEIGHT = 112, 15
FONT_ADVANCE, FONT_TOP = 4, 5


def tilted(name: str) -> bool:
    if name not in STICK:
        return False
    axis, direction = STICK[name]
    return pyxel.btnv(axis) * direction > STICK_DEADZONE


def held(name: str | None) -> bool:
    if name is None:
        return False
    return any(pyxel.btn(button) for button in CONTROLS[name].buttons) or tilted(name)


def shade(brightest: bool) -> int:
    levels = [sum(color.to_bytes(3, "big")) for color in pyxel.colors]
    return levels.index(max(levels) if brightest else min(levels))


def draw_banner(text: str) -> None:
    pyxel.camera()
    pyxel.rect(0, PAUSED_TOP, SCREEN_WIDTH, PAUSED_HEIGHT, shade(False))
    pyxel.text((SCREEN_WIDTH - len(text) * FONT_ADVANCE) // 2, PAUSED_TOP + FONT_TOP, text, shade(True))


class Player:
    def __init__(self, collection: Path, name: str, page: Page) -> None:
        self.name = name
        self.page = page
        self.cartridge = load_cartridge(collection, name)
        self.ram = bytearray(RAM_SIZE)
        self.inputs = bytearray()
        self.ghost: Ghost | None = None
        self.watch = Watch(name, self.cartridge)
        prepare(self.cartridge)
        self.music = Music(self.cartridge, page.muted())
        self.notice = 0
        self.power_on()

    def toggle_music(self) -> None:
        self.music.toggle()
        self.page.mute(self.music.off)
        self.notice = NOTICE_FRAMES
        self.announce()

    def power_on(self) -> None:
        self.ram[:] = bytes(RAM_SIZE)
        self.unlocked = self.page.unlocked(slug_of(self.name))
        self.cartridge.reset(self.ram, self.unlocked)
        self.inputs.clear()
        ram = bytes(self.ram)
        self.playing = not on_title(ram)
        self.endless, self.reached = self.cartridge.endless(ram), self.cartridge.level(ram)
        self.won = False
        self.paused = False
        self.watch.power_on()
        self.announce()

    def announce(self) -> None:
        state = (self.unlocked, self.playing, self.endless, self.reached, self.won, self.music.off)
        self.page.announce(Progress(self.name, self.cartridge.VERSION, *state, bytes(self.inputs)))

    def update(self) -> None:
        if pyxel.btnp(RESTART_KEY) or self.page.restart_requested():
            self.power_on()
        self.music.play(self.page.take())
        self.notice = max(0, self.notice - 1)
        if pyxel.btnp(MUTE_KEY):
            self.toggle_music()
        if pyxel.btnp(PAUSE_KEY) or self.page.pause_requested():
            self.paused = not self.paused
        if self.paused:
            return
        buttons = tuple(held(name) for name in BUTTONS)
        self.cartridge.step(self.ram, buttons)
        self.record(buttons)
        self.follow_ghost()
        attempt = self.watch.attempt(bytes(self.ram), len(self.inputs))
        if attempt is not None:
            self.page.attempted(attempt)
        if isinstance(self.cartridge, Sound):
            self.cartridge.play_sound(bytes(self.ram))

    def record(self, buttons: tuple[bool, ...]) -> None:
        ram = bytes(self.ram)
        if not self.won:
            self.inputs.append(packed(buttons))
            self.won = self.cartridge.won(ram)
            if self.won:
                self.unlock()
                self.announce()
                return
        self.follow(not on_title(ram), self.cartridge.endless(ram), self.cartridge.level(ram))

    def follow(self, playing: bool, endless: bool, level: int) -> None:
        if playing == self.playing and endless == self.endless and level <= self.reached:
            return
        self.playing, self.endless, self.reached = playing, endless, level
        self.announce()

    def follow_ghost(self) -> None:
        inputs = self.page.ghost()
        if self.ghost is None or self.ghost.inputs is not inputs:
            self.ghost = Ghost(self.cartridge, inputs) if inputs else None
        if self.ghost is not None:
            self.ghost.follow(len(self.inputs))

    def unlock(self) -> None:
        if self.unlocked:
            return
        self.page.unlock(slug_of(self.name))
        self.unlocked = True

    def draw(self) -> None:
        self.cartridge.draw(bytes(self.ram))
        draw_overlay(
            self.cartridge, bytes(self.ram), self.ghost, [self.page.deaths(), *self.watch.fallen], self.page.mouse
        )
        if self.paused:
            draw_banner(PAUSED)
        elif self.notice:
            draw_banner(MUSIC_OFF if self.music.off else MUSIC_ON)


def play(collection: Path, name: str, page: Page) -> None:
    start_pyxel(load_cartridge(collection, name), False)
    player = Player(collection, name, page)
    pyxel.run(player.update, player.draw)

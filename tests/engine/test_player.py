from collections.abc import Iterator

import pytest
import pyxel

from retrospeedlab.engine import player as player_module
from retrospeedlab.engine.cartridge import load_cartridge
from retrospeedlab.engine.collection import DEMO_COLLECTION, cartridge_name
from retrospeedlab.engine.ghost import NO_DEATHS, Attempt, Deaths
from retrospeedlab.engine.music import MUSIC_CHANNELS
from retrospeedlab.engine.player import CONTROLS, MUTE_KEY, Player, Progress
from retrospeedlab.engine.screen import HEADLESS

WALK = cartridge_name(DEMO_COLLECTION, "walk")
EFFECT_CHANNEL = 3
WALK_FRAMES = 240
MUTE_EVERY = 50
CHALLENGER = "march"
PAUSE_TAP, RESUME_TAP = 60, 120
# Pyxel's virtual gamepad on touch screens sends these gamepad buttons; its Y button stays unused
TOUCH_BUTTONS = {
    pyxel.GAMEPAD1_BUTTON_DPAD_UP: "UP",
    pyxel.GAMEPAD1_BUTTON_DPAD_DOWN: "DOWN",
    pyxel.GAMEPAD1_BUTTON_DPAD_LEFT: "LEFT",
    pyxel.GAMEPAD1_BUTTON_DPAD_RIGHT: "RIGHT",
    pyxel.GAMEPAD1_BUTTON_A: "A",
    pyxel.GAMEPAD1_BUTTON_B: "B",
    pyxel.GAMEPAD1_BUTTON_X: "B",
    pyxel.GAMEPAD1_BUTTON_START: "START",
    pyxel.GAMEPAD1_BUTTON_BACK: "SELECT",
}


class MusicPage:
    def __init__(self, muted: bool, take: str | None) -> None:
        self.mouse = False
        self.music_off = muted
        self.named = take
        self.saved: list[bool] = []
        self.announced: list[Progress] = []
        self.pause_taps: set[int] = set()
        self.frame = 0

    def announce(self, progress: Progress) -> None:
        self.announced.append(progress)

    def restart_requested(self) -> bool:
        return False

    def pause_requested(self) -> bool:
        self.frame += 1
        return self.frame in self.pause_taps

    def unlocked(self, slug: str) -> bool:
        return False

    def unlock(self, slug: str) -> None:
        pass

    def ghost(self) -> bytes:
        return b""

    def deaths(self) -> Deaths:
        return NO_DEATHS

    def attempted(self, attempt: Attempt) -> None:
        pass

    def muted(self) -> bool:
        return self.music_off

    def mute(self, muted: bool) -> None:
        self.saved.append(muted)

    def take(self) -> str | None:
        return self.named


def gains() -> list[float]:
    return [channel.gain for channel in pyxel.channels]


@pytest.fixture(autouse=True)
def loud_channels() -> Iterator[list[float]]:
    HEADLESS.stage(WALK, load_cartridge(DEMO_COLLECTION, WALK))
    loud = gains()
    yield loud
    for channel, gain in zip(pyxel.channels, loud, strict=True):
        channel.gain = gain


def loaded_takes(player: Player, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    loaded: list[str] = []
    monkeypatch.setattr(player.cartridge, "load_take", loaded.append)
    return loaded


def walking_right(name: str | None) -> bool:
    return name == "RIGHT"


def no_key(key: int) -> bool:
    return False


def walked(monkeypatch: pytest.MonkeyPatch, pressing_m: bool) -> tuple[list[bytes], list[bool]]:
    page = MusicPage(False, None)
    player = Player(DEMO_COLLECTION, WALK, page)
    frames = iter(range(WALK_FRAMES))

    def pressed(key: int) -> bool:
        return key == MUTE_KEY and pressing_m and next(frames) % MUTE_EVERY == 0

    monkeypatch.setattr(player_module, "held", walking_right)
    monkeypatch.setattr(pyxel, "btnp", pressed)
    ram: list[bytes] = []
    for _ in range(WALK_FRAMES):
        player.update()
        ram.append(bytes(player.ram))
    return ram, page.saved


def test_the_pause_button_of_a_phone_freezes_the_game_until_its_next_tap(monkeypatch: pytest.MonkeyPatch) -> None:
    page = MusicPage(False, None)
    page.pause_taps = {PAUSE_TAP, RESUME_TAP}
    player = Player(DEMO_COLLECTION, WALK, page)
    monkeypatch.setattr(player_module, "held", walking_right)
    monkeypatch.setattr(pyxel, "btnp", no_key)

    frames: list[int] = []
    for _ in range(WALK_FRAMES):
        player.update()
        frames.append(len(player.inputs))

    assert frames[PAUSE_TAP - 1 : RESUME_TAP - 1] == [PAUSE_TAP - 1] * (RESUME_TAP - PAUSE_TAP)
    assert frames[-1] == WALK_FRAMES - (RESUME_TAP - PAUSE_TAP)


def test_m_silences_the_music_and_keeps_the_sound_effects(loud_channels: list[float]) -> None:
    page = MusicPage(False, None)
    player = Player(DEMO_COLLECTION, WALK, page)

    player.toggle_music()

    assert [gains()[channel] for channel in MUSIC_CHANNELS] == [0.0] * len(MUSIC_CHANNELS)
    assert gains()[EFFECT_CHANNEL] == loud_channels[EFFECT_CHANNEL]
    assert page.saved == [True]
    assert page.announced[-1].muted


def test_m_again_brings_the_music_back(loud_channels: list[float]) -> None:
    page = MusicPage(False, None)
    player = Player(DEMO_COLLECTION, WALK, page)

    player.toggle_music()
    player.toggle_music()

    assert gains() == loud_channels
    assert page.saved == [True, False]
    assert not page.announced[-1].muted


def test_music_turned_off_in_another_game_stays_off(loud_channels: list[float]) -> None:
    page = MusicPage(True, None)
    Player(DEMO_COLLECTION, WALK, page)

    assert [gains()[channel] for channel in MUSIC_CHANNELS] == [0.0] * len(MUSIC_CHANNELS)
    assert gains()[EFFECT_CHANNEL] == loud_channels[EFFECT_CHANNEL]
    assert page.announced[-1].muted


def test_pressing_m_along_the_way_leaves_every_ram_frame_as_it_was(monkeypatch: pytest.MonkeyPatch) -> None:
    muted, toggles = walked(monkeypatch, True)
    loud, _ = walked(monkeypatch, False)

    assert toggles
    assert muted == loud


def test_the_take_the_page_names_is_the_one_that_plays(monkeypatch: pytest.MonkeyPatch) -> None:
    player = Player(DEMO_COLLECTION, WALK, MusicPage(False, CHALLENGER))
    loaded = loaded_takes(player, monkeypatch)

    player.update()
    player.update()

    assert loaded == [CHALLENGER]


def test_an_unknown_take_fails_loudly_instead_of_playing_silence() -> None:
    player = Player(DEMO_COLLECTION, WALK, MusicPage(False, "unknown"))

    with pytest.raises(ValueError, match="no music take 'unknown'"):
        player.update()


def test_without_an_answer_the_current_take_keeps_playing(monkeypatch: pytest.MonkeyPatch) -> None:
    player = Player(DEMO_COLLECTION, WALK, MusicPage(False, None))
    loaded = loaded_takes(player, monkeypatch)

    player.update()

    assert loaded == []


@pytest.mark.parametrize(("pad", "button"), TOUCH_BUTTONS.items())
def test_every_touch_button_presses_the_console_button_a_gamepad_presses(pad: int, button: str) -> None:
    assert pad in CONTROLS[button].buttons

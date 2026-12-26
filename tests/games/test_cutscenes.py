from dataclasses import dataclass
from importlib import import_module
from types import ModuleType

import pytest
from pytest_bdd import given, parsers, scenario, then, when

from retrospeedlab.arcade.console import cartridge
from retrospeedlab.engine.cartridge import MODE_ADDRESS, Cartridge
from retrospeedlab.games.shared.cutscene import TYPE_DELAY, TYPE_EVERY, Cutscene, Shot, typed
from retrospeedlab.games.shared.font import glyph_index
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames
from tests.games.test_speedrun import FIRST_MODES, STORIED

FEATURE = "features/cutscenes.feature"
PLAY_CAP = 10_000
storied = pytest.mark.parametrize("slug", STORIED, ids=STORIED)


@dataclass(slots=True)
class Play:
    slug: str
    module: Cartridge
    codes: ModuleType
    story: ModuleType
    ram: bytearray
    frames: int

    @property
    def mode(self) -> int:
        return self.ram[MODE_ADDRESS]

    def step(self, names: str) -> None:
        self.module.step(self.ram, buttons_of(names))

    def staged(self) -> bool:
        stage_mode = getattr(self.codes, FIRST_MODES[self.slug])
        return self.mode == stage_mode and self.module.level(bytes(self.ram)) == 0

    def sit_through(self, mode: int) -> None:
        for _ in range(PLAY_CAP):
            self.step("")
            if self.mode != mode:
                return
            self.frames += 1
        raise AssertionError(f"{self.slug} stays in mode {mode}")

    def shots(self) -> tuple[Shot, ...]:
        cutscenes: tuple[Cutscene, ...] = (self.story.INTRO, self.story.OUTRO)
        return tuple(shot for cutscene in cutscenes for shot in cutscene.shots)


def powered_on(slug: str) -> Play:
    module = cartridge(slug)
    ram = bytearray(module.RAM_SIZE)
    module.reset(ram, False)
    codes, story = (import_module(f"retrospeedlab.games.{slug}.{name}") for name in ("codes", "story"))
    return Play(slug, module, codes, story, ram, 0)


@given("the title of a game with a story", target_fixture="play")
@given("a game with a story", target_fixture="play")
def a_game_with_a_story(slug: str) -> Play:
    return powered_on(slug)


@given("a game with a story won along its full route", target_fixture="play")
def won_along_the_route(slug: str) -> Play:
    play = powered_on(slug)
    for buttons in route_frames(load_route(RUNS / slug / "full.route")):
        play.module.step(play.ram, buttons)
        if play.mode == play.codes.OUTRO:
            play.frames = 1
            return play
    raise AssertionError(f"The full route of {slug} never reaches the outro")


@when("START starts the campaign")
def start(play: Play) -> None:
    play.step("START")
    assert play.mode == play.codes.STORY
    play.frames = 1


@when("A is pressed on the first story frame")
@when("A is pressed during the outro")
def press_a(play: Play) -> None:
    play.step("A")


@when("nothing is pressed until the intro ends")
def watch_the_intro(play: Play) -> None:
    play.sit_through(play.codes.STORY)


@when("nothing is pressed until the outro ends")
def watch_the_outro(play: Play) -> None:
    play.sit_through(play.codes.OUTRO)


@then(parsers.parse("the first stage begins within {frames:d} frames"))
def stage_within(play: Play, frames: int) -> None:
    waited = 1
    while not play.staged() and waited < frames:
        play.step("")
        waited += 1
    assert play.staged()


@then("the first stage begins")
def stage_begins(play: Play) -> None:
    assert play.staged()


@then("the intro lasted exactly its frames")
def intro_length(play: Play) -> None:
    assert play.frames == play.story.INTRO.frames


@then("the outro lasted exactly its frames")
def outro_length(play: Play) -> None:
    assert play.frames == play.story.OUTRO.frames


@then(parsers.parse("its intro has {shots:d} shots and at most {frames:d} frames"))
def intro_size(play: Play, shots: int, frames: int) -> None:
    assert len(play.story.INTRO.shots) == shots and play.story.INTRO.frames <= frames


@then(parsers.parse("its outro has {shots:d} shots and at most {frames:d} frames"))
def outro_size(play: Play, shots: int, frames: int) -> None:
    assert len(play.story.OUTRO.shots) == shots and play.story.OUTRO.frames <= frames


@then(parsers.parse("no shot is longer than {frames:d} frames"))
def shot_clock(play: Play, frames: int) -> None:
    assert all(0 < shot.frames <= frames for shot in play.shots())


@then(parsers.parse("every caption has at most {lines:d} lines of at most {glyphs:d} glyphs of the shared font"))
def captions_fit(play: Play, lines: int, glyphs: int) -> None:
    for shot in play.shots():
        assert 0 < len(shot.lines) <= lines, shot.lines
        assert all(len(line) <= glyphs for line in shot.lines), shot.lines
        assert all(glyph_index(character) >= 0 for line in shot.lines for character in line)


@then(parsers.parse("every caption is typed in full at least {frames:d} frames before its shot ends"))
def captions_readable(play: Play, frames: int) -> None:
    assert all(typed_by(shot.lines) + frames <= shot.frames for shot in play.shots())


@then("the outro counts as won")
def outro_won(play: Play) -> None:
    assert play.codes.OUTRO in play.codes.WON and play.module.won(bytes(play.ram))


@then("the outro ends at once")
def outro_skipped(play: Play) -> None:
    assert play.mode != play.codes.OUTRO


@then("the game is still won")
def still_won(play: Play) -> None:
    assert play.module.won(bytes(play.ram))


def typed_by(lines: tuple[str, ...]) -> int:
    clock = TYPE_DELAY + TYPE_EVERY * sum(len(line) for line in lines)
    assert typed(lines, clock) == lines and typed(lines, clock - 1) != lines
    return clock


@storied
@scenario(FEATURE, "A fresh press on the first story frame skips the intro")
def test_a_fresh_press_skips_the_intro(slug: str) -> None:
    assert slug in STORIED


@storied
@scenario(FEATURE, "An unskipped intro lasts exactly its frames")
def test_an_unskipped_intro_lasts_its_frames(slug: str) -> None:
    assert slug in STORIED


@storied
@scenario(FEATURE, "The cutscenes keep to their length")
def test_the_cutscenes_keep_to_their_length(slug: str) -> None:
    assert slug in STORIED


@storied
@scenario(FEATURE, "Every caption fits and stays readable")
def test_every_caption_fits(slug: str) -> None:
    assert slug in STORIED


@storied
@scenario(FEATURE, "An unskipped outro counts as won and lasts exactly its frames")
def test_an_unskipped_outro_lasts_its_frames(slug: str) -> None:
    assert slug in STORIED


@storied
@scenario(FEATURE, "A fresh press in the outro jumps to the time")
def test_a_fresh_press_skips_the_outro(slug: str) -> None:
    assert slug in STORIED

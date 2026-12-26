import json
import subprocess
from pathlib import Path

import pytest
from pytest_bdd import scenarios, then, when

from retrospeedlab.backend.games.story import TITLE_FRAMES, has_intro, intro_movie, intro_seconds, render_intro
from retrospeedlab.backend.live.video import VideoFile
from retrospeedlab.engine.cartridge import MODE_ADDRESS
from retrospeedlab.engine.collection import GAMES_COLLECTION
from retrospeedlab.engine.movie import replay
from retrospeedlab.games.comet_courier import codes

scenarios("features/story_intros.feature")

SLUG = "comet_courier"
NO_STORY = "no_such_game"


@then("Pip Express has an intro and a game without a story module has none")
def told_games() -> None:
    assert has_intro(SLUG) and not has_intro(NO_STORY)


@when("the backend plays the intro of Pip Express", target_fixture="modes")
def played() -> list[int]:
    return [console.ram[MODE_ADDRESS] for console in replay(intro_movie(SLUG), GAMES_COLLECTION, False)]


@then("the clip shows the title, then the story, and ends as the first stage begins")
def title_story_stage(modes: list[int]) -> None:
    assert modes[:TITLE_FRAMES] == [codes.TITLE] * TITLE_FRAMES
    assert set(modes[TITLE_FRAMES:-1]) == {codes.STORY}
    assert modes[-1] == codes.INTRO


@when("the backend renders the intro of Pip Express", target_fixture="story")
def rendered(tmp_path: Path) -> VideoFile:
    story = VideoFile(tmp_path, "story.mp4")
    render_intro(SLUG, story)
    return story


@then("the story video has a picture, sound and the length of the intro")
def clip(story: VideoFile) -> None:
    fields = ["-show_entries", "stream=codec_type:format=duration", "-of", "json"]
    shown = subprocess.run(["ffprobe", "-v", "error", *fields, str(story.path)], check=True, capture_output=True)
    probe = json.loads(shown.stdout)
    assert story.version is not None
    assert {stream["codec_type"] for stream in probe["streams"]} == {"video", "audio"}
    assert float(probe["format"]["duration"]) == pytest.approx(intro_seconds(SLUG), abs=0.1)

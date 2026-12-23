import json
import subprocess
from pathlib import Path

import pytest
from pydantic import ValidationError

from retrospeedlab.backend.promotion.copy import ShortCopy, ShortVariant
from retrospeedlab.backend.promotion.dimensions import ENDINGS
from retrospeedlab.backend.promotion.event import Footage, Soundtrack
from retrospeedlab.backend.promotion.settings import GAME_MUSIC, SETTINGS_FILE, Music, Track, promotion_file
from retrospeedlab.backend.promotion.short.clock import shown
from retrospeedlab.backend.promotion.short.hud import hud_of, layouts
from retrospeedlab.backend.promotion.short.render import ffmpeg, has_effects, render_short
from retrospeedlab.backend.promotion.short.timeline import HOOK_SECONDS, Cut, beat_of, cues, cut_of, music_shift

SOURCE_SECONDS = 6.0
SAVED_SECONDS = 1.5
COLLECTION = [
    "blinkwisp", "caromfist", "cinderhook", "comet_courier", "counterfall", "deepset", "drumfort", "duskstep",
    "embercairn", "floeporter", "fusehop", "goose_joust", "hailward", "hushbeat", "keytooth", "milkhop",
    "quilt_night", "saltskid", "scarabogey", "sluicewell", "sumspire", "tiltknight", "windrung", "zenith_rush",
]  # fmt: skip
MUSIC_SECONDS = 40.0
TIMER_PIXEL = (894, 500)
COLOR_TOLERANCE = 12
RGB = 3
COPY = ShortCopy(
    variants=[
        ShortVariant(title="Stage 1 in 6 s", hook="The AI clears Stage 1 in 6 s"),
        ShortVariant(title="Can you beat 6 s?", hook="Can you beat the AI's 6 s?"),
    ],
    description="Stage 1 in 6 s.",
    start="Stage 1. Go.",
    chase="Time to beat: 6 s",
    finish="6 s flat",
)


def probed(video: Path) -> dict:
    fields = ["-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json"]
    shown = subprocess.run(["ffprobe", "-v", "error", *fields, str(video)], check=True, capture_output=True, text=True)
    return json.loads(shown.stdout)


def level_video(source: Path, sounds: list[int]) -> Path:
    picture = ["-f", "lavfi", "-i", f"testsrc2=size=512x480:rate=60:duration={SOURCE_SECONDS}"]
    tones = [
        ["-f", "lavfi", "-i", f"sine=frequency={hertz}:duration={SOURCE_SECONDS}:sample_rate=22050"] for hertz in sounds
    ]
    maps = ["-map", "0:v", *(argument for index in range(len(sounds)) for argument in ("-map", f"{index + 1}:a"))]
    command = [ffmpeg(), "-v", "error", "-y", *picture, *(part for tone in tones for part in tone), *maps]
    subprocess.run([*command, "-ac", "1", "-shortest", str(source)], check=True)
    return source


def test_only_a_video_with_an_effects_stream_has_effects(tmp_path: Path) -> None:
    assert has_effects(level_video(tmp_path / "stems.mp4", [440, 880]))
    assert not has_effects(level_video(tmp_path / "mixed.mp4", [440]))


def test_a_short_is_vertical_with_audio_and_the_planned_length(tmp_path: Path) -> None:
    source = level_video(tmp_path / "level.mp4", [440, 880])
    music = tmp_path / "music.m4a"
    tune = ["-f", "lavfi", "-i", f"sine=frequency=220:duration={MUSIC_SECONDS}:sample_rate=48000"]
    subprocess.run([ffmpeg(), "-v", "error", "-y", *tune, "-ac", "2", "-c:a", "aac", str(music)], check=True)
    footage = Footage(source, SOURCE_SECONDS, 0.0, False, "Cinderhook", SAVED_SECONDS)
    cut = cut_of(footage)

    hud = hud_of("cinderhook")
    rendered = render_short(
        footage, Soundtrack(music, 30.0, 130.0), hud, COPY, COPY.variants[0], ENDINGS["beat"], tmp_path / "short"
    )

    probe = probed(rendered.video)
    video = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    assert (video["width"], video["height"]) == (1080, 1920)
    assert any(stream["codec_type"] == "audio" for stream in probe["streams"])
    assert float(probe["format"]["duration"]) == pytest.approx(cut.total, abs=0.1)
    assert rendered.still.is_file()
    assert sorted(path.name for path in rendered.video.parent.glob("*.mp4")) == ["short.mp4"]
    fill = bytes.fromhex(hud.fill.removeprefix("0x"))
    covered = pixel(rendered.video, 3.0)
    assert len(covered) == len(fill)
    assert all(abs(shown - wanted) <= COLOR_TOLERANCE for shown, wanted in zip(covered, fill, strict=True))


def pixel(video: Path, at: float) -> bytes:
    x, y = TIMER_PIXEL
    crop = ["-vf", f"crop=2:2:{x}:{y}", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    taken = subprocess.run([ffmpeg(), "-v", "error", "-ss", str(at), "-i", str(video), *crop], capture_output=True)
    return taken.stdout[:RGB]


def test_every_collection_game_hides_its_timer() -> None:
    assert sorted(layouts()) == COLLECTION


def test_the_clock_lands_on_the_verified_time() -> None:
    assert shown(6056 / 60) == "1:40.93"
    assert shown(SOURCE_SECONDS) == "0:06.00"


def test_every_collection_game_has_its_own_music_track() -> None:
    games = promotion_file(SETTINGS_FILE).music.games
    assert sorted(games) == COLLECTION
    files = [track.file for track in games.values() if isinstance(track, Track)]
    assert len(set(files)) == len(files)
    assert "Phantom-Frequency.m4a" not in files


def test_hushbeat_keeps_its_own_game_music_by_choice() -> None:
    music = promotion_file(SETTINGS_FILE).music
    assert music.games["hushbeat"] == GAME_MUSIC
    assert music.soundtrack("hushbeat") is None
    assert music.choice("deepset") != GAME_MUSIC
    with pytest.raises(ValidationError):
        Music.model_validate({"directory": "/app/music", "games": {"hushbeat": "silence"}})


def test_a_game_music_short_takes_the_full_mix_with_plain_caption_timing(tmp_path: Path) -> None:
    source = level_video(tmp_path / "level.mp4", [440])
    footage = Footage(source, SOURCE_SECONDS, 0.0, False, "Hushbeat", SAVED_SECONDS)
    cut = cut_of(footage)

    rendered = render_short(
        footage, None, hud_of("hushbeat"), COPY, COPY.variants[0], ENDINGS["beat"], tmp_path / "short"
    )

    probe = probed(rendered.video)
    assert any(stream["codec_type"] == "audio" for stream in probe["streams"])
    assert float(probe["format"]["duration"]) == pytest.approx(cut.total, abs=0.1)
    hook, *_ = cues(COPY, COPY.variants[0], cut, None)
    assert hook.end == HOOK_SECONDS


def test_an_unmapped_game_has_no_soundtrack() -> None:
    with pytest.raises(ValueError, match="maps no music track to nogame"):
        promotion_file(SETTINGS_FILE).music.soundtrack("nogame")


def test_the_record_lands_on_a_downbeat_and_captions_on_beats() -> None:
    cut = Cut(start=117.8, end=136.2, level_start=129.8, final=True)
    bpm = 131.0
    beat, shift = beat_of(cut, bpm), music_shift(cut, bpm)
    bar = 4 * beat.period
    assert abs(shift) <= bar / 2
    bars = (cut.finish_at + shift) / bar
    assert bars == pytest.approx(round(bars))
    for cue in cues(COPY, COPY.variants[0], cut, beat)[1:]:
        assert (cue.start - beat.first) / beat.period == pytest.approx(round((cue.start - beat.first) / beat.period))

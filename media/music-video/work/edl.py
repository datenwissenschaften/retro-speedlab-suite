import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
SONG = ROOT / "song.mp3"
FPS = 60
BEATS = json.loads((ROOT / "work" / "beats.json").read_text())
DOWNBEAT_PHASE = 2
DOWNBEATS = BEATS[DOWNBEAT_PHASE::4]
SEQUENCE = ROOT / "sequence-export-1795804019076.mp4"
SEQUENCE_AT = 68.903
SEQUENCE_THIRD_CUT = 16.733
CHORUS_BEATS = 100


def duration_of(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    return float(out.stdout)


MUSIC_END = duration_of(SONG)
END = MUSIC_END + 0.5
FINAL_HIT = DOWNBEATS[96]


def bar(position: float) -> float:
    whole = int(position)
    frac = position - whole
    if frac == 0:
        return DOWNBEATS[whole]
    return DOWNBEATS[whole] + frac * (DOWNBEATS[whole + 1] - DOWNBEATS[whole])


def frame(t: float) -> int:
    return round(t * FPS)


GAMES = json.loads((ROOT / "data" / "games.json").read_text())
TITLE = {g["slug"]: g["title"] for g in GAMES}
RECORD = {g["slug"]: g["run"]["seconds"] for g in GAMES if g["run"]["won"]}
FINISHES = ("comet_courier", "blinkwisp", "floeporter", "caromfist", "drumfort", "zenith_rush")
PREVIOUS = {s: json.loads((ROOT / "data" / f"{s}.json").read_text())["history"][-2]["seconds"] for s in FINISHES}

MASKS = {
    "zenith_rush": [(94, 0, 68, 11)],
    "comet_courier": [(170, 0, 86, 28)],
    "drumfort": [(198, 16, 58, 13)],
    "sumspire": [(198, 0, 58, 14)],
    "blinkwisp": [(170, 0, 86, 28)],
    "deepset": [(168, 0, 88, 20)],
    "hushbeat": [(168, 0, 88, 11)],
    "cinderhook": [(168, 0, 88, 22)],
    "counterfall": [(168, 0, 88, 23)],
    "caromfist": [(204, 0, 52, 11)],
    "embercairn": [(178, 1, 78, 12)],
    "milkhop": [(208, 1, 48, 12)],
    "saltskid": [(184, 0, 72, 18)],
    "sluicewell": [(200, 74, 50, 22)],
    "windrung": [(138, 1, 48, 12)],
    "scarabogey": [(208, 0, 48, 10)],
    "floeporter": [(200, 1, 56, 12)],
    "tiltknight": [(118, 2, 52, 12)],
    "duskstep": [(196, 1, 60, 12)],
    "fusehop": [(148, 2, 50, 12)],
    "keytooth": [(134, 0, 76, 28)],
    "goose_joust": [(180, 0, 76, 13)],
    "quilt_night": [(206, 0, 50, 12)],
    "hailward": [(206, 0, 50, 13)],
}

FINISH_MASKS = {"comet_courier": [(40, 114, 176, 11)]}

MOVIES = ("scarabogey",)


def source(slug: str) -> Path:
    return RUNS / (f"movie_{slug}.mp4" if slug in MOVIES else f"{slug}.mp4")


IVORY = (255, 248, 232)
BRASS = (230, 184, 92)
MUTED = (200, 189, 169)
GREEN = (61, 220, 132)
DISPLAY = "Limelight"


@dataclass
class Cue:
    text: str
    font: str
    size: int
    color: tuple
    x: float
    y: float
    t_in: float
    t_out: float
    anchor: str = "mm"


@dataclass
class Shot:
    kind: str
    start: float
    end: float
    slug: str = ""
    src: float = 0.0
    clock: str = "none"
    kill: float = 0.0
    cues: list = field(default_factory=list)
    lyrics: str = ""
    records: list = field(default_factory=list)

    @property
    def video(self) -> Path:
        return source(self.slug)

    @property
    def record(self) -> float:
        return RECORD[self.slug]

    @property
    def label(self) -> str:
        return "AI FULL-RUN RECORD"


LYRIC_LEAD = 0.6
LYRIC_MIN_LEAD = 0.15
LYRIC_HOLD = 0.9
FIRST_WORD_MAX = 0.5


@dataclass(slots=True)
class Lyric:
    text: str
    t_in: float
    t_out: float
    words: list[tuple[float, float]]


def lyric_cues() -> list[Lyric]:
    lines = json.loads((ROOT / "work" / "lyrics.json").read_text(encoding="utf-8"))
    starts, ends = [line["start"] for line in lines], [line["end"] for line in lines]
    shown = [
        min(starts[i] - LYRIC_MIN_LEAD, max(starts[i] - LYRIC_LEAD, ends[i - 1] + 0.1 if i else 0.0))
        for i in range(len(lines))
    ]
    shown[0] = word_times(lines[0]["words"])[0][0]
    hidden = [
        min(ends[i] + LYRIC_HOLD, shown[i + 1] - 0.05) if i + 1 < len(lines) else ends[i] + LYRIC_HOLD
        for i in range(len(lines))
    ]
    return [Lyric(line["text"], shown[i], hidden[i], word_times(line["words"])) for i, line in enumerate(lines)]


def word_times(words: list[dict]) -> list[tuple[float, float]]:
    times = [(w["start"], w["end"]) for w in words]
    first_start, first_end = times[0]
    return [(max(first_start, first_end - FIRST_WORD_MAX), first_end), *times[1:]]


LYRICS = lyric_cues()

WALL_ORDER = [
    "comet_courier", "blinkwisp", "zenith_rush", "drumfort", "sumspire", "counterfall",
    "cinderhook", "deepset", "hushbeat", "sluicewell", "saltskid", "keytooth",
    "embercairn", "scarabogey", "hailward", "quilt_night", "caromfist", "floeporter",
    "goose_joust", "fusehop", "milkhop", "tiltknight", "windrung", "duskstep",
]  # fmt: skip

WALL_FROM: dict[str, float] = {}


def line(text: str, size: int, y: float, a: float, b: float, color: tuple = IVORY) -> Cue:
    return Cue(text, DISPLAY, size, color, 960, y, bar(a), bar(b))


def side(slug: str, src: float, a: float, b: float) -> Shot:
    return Shot("stage", bar(a), bar(b), slug, src, "record", lyrics="bottom")


def montage(slug: str, src: float, a: float, b: float) -> Shot:
    return Shot("game", bar(a), bar(b), slug, src, "record")


def finish(slug: str, a: float, kill: float, b: float) -> Shot:
    return Shot("stage", bar(a), bar(b), slug, 0.0, "finish", bar(kill), lyrics="bottom")


def chorus_offset() -> float:
    first = min(range(len(BEATS)), key=lambda i: abs(BEATS[i] - SEQUENCE_AT))
    return SEQUENCE_AT + BEATS[first + CHORUS_BEATS] - BEATS[first]


SEQUENCE_LENGTH = duration_of(SEQUENCE)
SECOND_CHORUS_AT = frame(chorus_offset()) / FPS


def sequence(at: float, length: float, records: list[tuple[str, float]]) -> Shot:
    return Shot("sequence", at, at + length, src=0.0, kill=length, lyrics="chorus", records=records)


def wall(a: float, b: float, cues: list[Cue], lyrics: str) -> Shot:
    return Shot("wall", bar(a), bar(b), cues=cues, lyrics=lyrics)


def intro() -> list[Shot]:
    power_on = frame(LYRICS[0].t_in) / FPS
    standby = Shot("black", 0.0, power_on)
    power = Shot("power", power_on, bar(7), "zenith_rush", 2 / FPS, "tick", lyrics="bottom")
    title = Shot("title", bar(7), bar(9))
    games = wall(9, 11, [line("24 games.", 170, 560, 9, 11 - 0.06)], "")
    stream = Shot(
        "stream", bar(11), bar(13), "embercairn", 96.0,
        cues=[line("An AI speedruns them.", 110, 470, 11, 13 - 0.04), line("Against you.", 110, 620, 12, 13 - 0.04, BRASS)],
    )  # fmt: skip
    reel = [
        montage("saltskid", 172.5, 13, 14),
        montage("embercairn", 213.5, 14, 15),
        montage("cinderhook", 160.0, 15, 15.5),
        montage("sluicewell", 155.5, 15.5, 16),
        montage("counterfall", 216.9, 16, 16.5),
        montage("hushbeat", 432.0, 16.5, 17),
    ]
    return [standby, power, title, games, stream, *reel]


def first_half() -> list[Shot]:
    verse = [
        side("keytooth", 173.0, 17, 19),
        side("blinkwisp", 246.0, 19, 21),
        side("tiltknight", 52.0, 21, 23),
        side("drumfort", 96.0, 23, 26),
    ]
    build = [side("milkhop", 201.0, 26, 27), side("goose_joust", 30.0, 27, 28), side("duskstep", 141.0, 28, 29),
             side("windrung", 182.0, 29, 30), Shot("stage", bar(30), SEQUENCE_AT, "caromfist", 131.0, "record", lyrics="bottom")]  # fmt: skip
    chorus = [sequence(SEQUENCE_AT, SEQUENCE_LENGTH, [("comet_courier", bar(36)), ("blinkwisp", bar(39))])]
    gap = [
        Shot("game", SEQUENCE_AT + SEQUENCE_LENGTH, bar(41), "hailward", 120.0, "record"),
        montage("quilt_night", 260.0, 41, 41.5),
        montage("deepset", 330.0, 41.5, 42),
    ]
    return [*verse, *build, *chorus, *gap]


def second_half() -> list[Shot]:
    verse = [
        Shot("stream", bar(42), bar(44), "hushbeat", 900.0, lyrics="bottom"),
        side("fusehop", 166.0, 44, 46),
        side("floeporter", 150.0, 46, 48),
        side("sumspire", 120.0, 48, 51),
    ]
    build = [side("counterfall", 300.0, 51, 52), side("cinderhook", 260.0, 52, 53), side("embercairn", 120.0, 53, 54),
             side("saltskid", 60.0, 54, 55), Shot("stage", bar(55), SECOND_CHORUS_AT, "sluicewell", 60.0, "record", lyrics="bottom")]  # fmt: skip
    chorus = [sequence(SECOND_CHORUS_AT, SEQUENCE_THIRD_CUT, [("floeporter", bar(61))])]
    gap = [
        Shot("game", SECOND_CHORUS_AT + SEQUENCE_THIRD_CUT, bar(63.5), "keytooth", 300.0, "record"),
        montage("tiltknight", 80.0, 63.5, 64),
    ]
    bridge = [side("sumspire", 200.0, 64, 65), side("blinkwisp", 100.0, 65, 66), side("deepset", 200.0, 66, 67),
              side("hailward", 60.0, 67, 68), side("quilt_night", 100.0, 68, 69)]  # fmt: skip
    return [*verse, *build, *chorus, *gap, *bridge]


def finale() -> list[Shot]:
    rush = [
        montage("windrung", 300.0, 69, 69.5), montage("duskstep", 250.0, 69.5, 70), montage("caromfist", 230.0, 70, 70.5),
        montage("fusehop", 300.0, 70.5, 71), montage("hailward", 250.0, 71, 71.5), montage("quilt_night", 400.0, 71.5, 72),
    ]  # fmt: skip
    sleepless = Shot(
        "side", bar(72), bar(74), "zenith_rush", 150.0, "record",
        cues=[
            Cue("It never sleeps.", DISPLAY, 76, IVORY, 96, 480, bar(72.5), bar(74) - 0.3, "ls"),
            Cue("It gets faster every day.", DISPLAY, 76, BRASS, 96, 600, bar(73), bar(74) - 0.3, "ls"),
        ],
    )  # fmt: skip
    faster = [
        montage("comet_courier", 188.5, 74, 74.5), montage("embercairn", 264.5, 74.5, 75),
        montage("saltskid", 280.5, 75, 75.5), montage("cinderhook", 330.0, 75.5, 76),
    ]  # fmt: skip
    chorus = [
        wall(76, 80, [], "chorus"), finish("caromfist", 80, 81, 82), finish("drumfort", 82, 83, 84),
        side("hailward", 300.0, 84, 86), finish("zenith_rush", 86, 87, 88),
    ]  # fmt: skip
    outro = [side("goose_joust", 100.0, 88, 90), side("milkhop", 380.0, 90, 92)]
    free = wall(
        92,
        94,
        [
            line("All 24 free in your browser.", 104, 470, 92, 94 - 0.06),
            line("Race the AI's times.", 104, 620, 93, 94 - 0.06, BRASS),
        ],
        "",
    )
    end = Shot(
        "end", bar(94), bar(96),
        cues=[
            Cue("Play free and race the AI", DISPLAY, 60, IVORY, 960, 700, bar(95), END + 1),
            Cue("www.retrospeedlab.com", DISPLAY, 60, BRASS, 960, 795, bar(95) + 0.25, END + 1),
        ],
    )  # fmt: skip
    return [*rush, sleepless, *faster, *chorus, *outro, free, end, Shot("credit", bar(96), END)]


def shots() -> list[Shot]:
    return [*intro(), *first_half(), *second_half(), *finale()]


if __name__ == "__main__":
    print("bars", len(DOWNBEATS), "final hit", FINAL_HIT, "music end", MUSIC_END, "END", END)
    timeline = shots()
    for prev, nxt in zip(timeline, timeline[1:]):
        assert frame(prev.end) == frame(nxt.start), (prev.kind, prev.slug, prev.end, nxt.start)
    for s in timeline:
        print(
            f"{s.kind:6s} {s.slug:14s} {s.start:7.3f} -> {s.end:7.3f} src={s.src:.2f} clock={s.clock} lyrics={s.lyrics}"
        )
    for lyric in LYRICS:
        print(f"{lyric.t_in:7.2f} {lyric.t_out:7.2f} {lyric.words[0][0]:7.2f} {lyric.text}")

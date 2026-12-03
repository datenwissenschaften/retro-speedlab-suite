from retrospeedlab.games.hushbeat.codes import BAR, TEMPO_BANNER, TEMPO_UP
from retrospeedlab.games.hushbeat.effects import banner, signal
from retrospeedlab.games.hushbeat.layout import BAR_BEAT, BEAT_LENGTH, BEAT_PHASE, PENDING_TEMPO, SONG_BAR, TEMPO
from retrospeedlab.games.hushbeat.tuning import BEAT_LADDER, BEATS_PER_BAR, FRAMES_PER_MINUTE


def bpm(tempo: int) -> int:
    return FRAMES_PER_MINUTE // BEAT_LADDER[tempo]


def apply_tempo(ram: bytearray) -> None:
    ram[TEMPO] = ram[PENDING_TEMPO]
    ram[BEAT_LENGTH] = BEAT_LADDER[ram[TEMPO]]
    signal(ram, BAR)


def reset_clock(ram: bytearray) -> None:
    ram[BEAT_PHASE], ram[BAR_BEAT], ram[SONG_BAR] = 0, 0, 0
    apply_tempo(ram)


def downbeat(ram: bytearray) -> None:
    if ram[PENDING_TEMPO] > ram[TEMPO]:
        signal(ram, TEMPO_UP)
        banner(ram, TEMPO_BANNER)
    ram[SONG_BAR] = (ram[SONG_BAR] + 1) & 0xFF
    apply_tempo(ram)


def tick(ram: bytearray) -> bool:
    ram[BEAT_PHASE] += 1
    if ram[BEAT_PHASE] < ram[BEAT_LENGTH]:
        return False
    ram[BEAT_PHASE] = 0
    ram[BAR_BEAT] = (ram[BAR_BEAT] + 1) % BEATS_PER_BAR
    if not ram[BAR_BEAT]:
        downbeat(ram)
    return True

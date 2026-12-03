import pyxel

from retrospeedlab.engine.cartridge import RAM_SIZE, load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.hailward import cartridge
from retrospeedlab.games.hailward.audio import song_voices
from retrospeedlab.games.hailward.codes import TITLE
from retrospeedlab.games.hailward.endless_waves import CAPPED_FROM, endless_wave
from retrospeedlab.games.hailward.layout import MODE
from retrospeedlab.games.hailward.overlays import FLASH_LESSON, FOCUS_LESSON, SWING_LESSON, goal_line
from retrospeedlab.games.hailward.songs import SONGS
from retrospeedlab.games.hailward.tuning import SCREEN_WIDTH
from retrospeedlab.games.hailward.waves import WAVES
from retrospeedlab.games.shared.font import text_width
from tests.games.hailward.helpers import booted

COLLECTION = GAMES_COLLECTION
SLUG = "hailward"
BANK_SIZE = 256
MARGIN = 8
SEED = 0x4D2


def test_the_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, cartridge_name(COLLECTION, SLUG))

    assert loaded.TITLE == "Hailward"
    assert loaded.RAM_SIZE == RAM_SIZE


def test_reset_shows_the_title_screen() -> None:
    assert booted(False)[MODE] == TITLE


def test_every_sprite_sits_inside_its_image_bank() -> None:
    for name, (bank, x, y, width, height) in cartridge.SPRITES.items():
        assert 0 <= bank <= 2, name
        assert width > 0 and height > 0, name
        assert x + width <= BANK_SIZE and y + height <= BANK_SIZE, name


def test_every_night_card_fits_on_the_screen() -> None:
    waves = (*WAVES, *(endless_wave(SEED, number) for number in range(CAPPED_FROM + 2)))
    for wave in waves:
        assert text_width(wave.name, 2) <= SCREEN_WIDTH - 2 * MARGIN, wave.name
        for line in (wave.line, goal_line(wave)):
            assert text_width(line, 1) <= SCREEN_WIDTH - 2 * MARGIN, line
    for lesson in (SWING_LESSON, FOCUS_LESSON, FLASH_LESSON):
        assert text_width(lesson, 1) <= SCREEN_WIDTH - 2 * MARGIN, lesson


def test_every_voice_of_a_shanty_plays_as_long_as_the_others() -> None:
    HEADLESS.stage(cartridge.__name__, cartridge)
    for song in SONGS:
        lengths: set[float] = set()
        for code in song_voices(song):
            pyxel.sounds[0].mml(code)
            seconds = pyxel.sounds[0].total_sec()
            assert seconds is not None
            lengths.add(round(seconds, 2))
        assert len(lengths) == 1, (song.tempo, lengths)

from retrospeedlab.games.embercairn import cartridge
from retrospeedlab.games.embercairn.codes import BOSS_BANNER, COLD_BANNER, NIGHT_BANNER, QUOTA_BANNER
from retrospeedlab.games.embercairn.endless_waves import HINT
from retrospeedlab.games.embercairn.hud import banner_text
from retrospeedlab.games.embercairn.layout import BANNER_KIND, BANNER_VALUE
from retrospeedlab.games.embercairn.nights import NIGHTS
from retrospeedlab.games.embercairn.pickview import UPGRADE_TEXT
from retrospeedlab.games.embercairn.screens import goal_line
from retrospeedlab.games.embercairn.tuning import SCREEN_WIDTH
from retrospeedlab.games.shared.font import text_width

BANK_SIZE = 256
MARGIN = 8
BANNERS = (NIGHT_BANNER, BOSS_BANNER, QUOTA_BANNER, COLD_BANNER)
LARGEST = 255


def test_every_sprite_sits_inside_its_image_bank() -> None:
    for name, (bank, x, y, width, height) in cartridge.SPRITES.items():
        assert 0 <= bank <= 2, name
        assert width > 0 and height > 0, name
        assert x + width <= BANK_SIZE and y + height <= BANK_SIZE, name


def test_every_line_of_text_fits_on_the_screen() -> None:
    lines = [plan.hint for plan in NIGHTS] + [goal_line(plan) for plan in NIGHTS] + [HINT]
    lines += [text for pair in UPGRADE_TEXT for text in pair]
    banners = [banner_text(bannered(kind), plan) for kind in BANNERS for plan in NIGHTS]

    assert all(text_width(line, 1) <= SCREEN_WIDTH - 2 * MARGIN for line in lines + [small for small, _ in banners])
    assert all(text_width(big, 2) <= SCREEN_WIDTH - 2 * MARGIN for _, big in banners)
    assert all(text_width(plan.name, 2) <= SCREEN_WIDTH - 2 * MARGIN for plan in NIGHTS)


def bannered(kind: int) -> bytes:
    ram = bytearray(cartridge.RAM_SIZE)
    ram[BANNER_KIND], ram[BANNER_VALUE] = kind, LARGEST
    return bytes(ram)

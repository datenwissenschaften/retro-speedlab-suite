from retrospeedlab.games.keytooth.endless_floors import HINT
from retrospeedlab.games.keytooth.floors import FLOORS
from retrospeedlab.games.keytooth.hud import RELIC_TEXT
from retrospeedlab.games.keytooth.tuning import SCREEN_WIDTH
from retrospeedlab.games.shared.font import text_width

MARGIN = 8


def test_every_line_of_text_fits_on_the_screen() -> None:
    lines = [plan.hint for plan in FLOORS] + [HINT] + [text for pair in RELIC_TEXT for text in pair]

    assert all(text_width(line, 1) <= SCREEN_WIDTH - 2 * MARGIN for line in lines)
    assert all(text_width(plan.name, 2) <= SCREEN_WIDTH - 2 * MARGIN for plan in FLOORS)

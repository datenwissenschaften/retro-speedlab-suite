from dataclasses import dataclass

from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.font import FontSheet, write_centered

PROMPT = "PRESS START"
BADGE = "SELECT: ENDLESS"
NUMBER_Y = 8
LOGO_Y = 24
HOOK_Y = 72
PROMPT_Y = 202
BADGE_Y = 226
BLINK = 32


@dataclass(slots=True, frozen=True)
class TitleInk:
    text: int
    shadow: int
    accent: int


def draw_title_text(sheet: FontSheet, number: int, hook: str, unlocked: bool, frame: int, ink: TitleInk) -> None:
    write_centered(sheet, NUMBER_Y, f"RetroSpeedLab24 #{number}", (ink.accent, ink.shadow), 1)
    write_centered(sheet, HOOK_Y, hook, (ink.text, ink.shadow), 1)
    if frame // BLINK % 2 == 0:
        write_centered(sheet, PROMPT_Y, PROMPT, (ink.text, ink.shadow), 2)
    if unlocked:
        draw_card(sheet, BADGE_Y, BADGE, (ink.shadow, ink.accent))

from dataclasses import dataclass

import typer

from retrospeedlab.addresses import GAMES_URL, WWW_URL
from retrospeedlab.utm import utm_link

UTM_SOURCE = "twitch"
CAMPAIGN = "panel"
# Twitch has no API for panels, so the owner pastes these; the limits are the panel editor's
TITLE_LIMIT = 40
DESCRIPTION_LIMIT = 1000


@dataclass(slots=True)
class Panel:
    key: str
    title: str
    text: str
    label: str
    link: str


def panel(key: str, title: str, text: str, label: str, url: str) -> Panel:
    return Panel(key, title, text, label, utm_link(url, UTM_SOURCE, CAMPAIGN, key))


PANELS = [
    panel(
        "how-it-works",
        "How it works",
        "An AI speedruns RetroSpeedLab24, 24 original 8-bit games written with Claude. Search workers try millions "
        "of inputs from save states, and every run is proven frame-exact from power-on.",
        "How the AI plays",
        f"{WWW_URL}/how-it-works",
    ),
    panel(
        "play",
        "Play the games",
        "Every game on stream runs in your browser. Play it, rate it and set a highscore.",
        "Play RetroSpeedLab24",
        f"{GAMES_URL}/",
    ),
    panel(
        "progress",
        "Every run",
        "Each game's proven run, its splits and the level the search works on right now.",
        "See the progress",
        f"{WWW_URL}/progress",
    ),
    panel(
        "boards",
        "Leaderboards",
        "The best human times on every game, next to the AI's record.",
        "See the boards",
        f"{WWW_URL}/boards",
    ),
]

app = typer.Typer()


def panel_text(shown: Panel) -> str:
    return f"{shown.text}\n\n[{shown.label}]({shown.link})"


@app.command()
def panels() -> None:
    for shown in PANELS:
        typer.echo(f"{shown.title}\n\n{panel_text(shown)}\n")


if __name__ == "__main__":
    app()

from retrospeedlab.addresses import TWITCH_CHANNEL, WWW_URL
from retrospeedlab.docs_site.payloads import Game, GameRun
from retrospeedlab.games.shared.clock import FRAMES_PER_SECOND, stopwatch

COMPANY = "Dr. Franke Datenwissenschaften OÜ"
WEBSITE_TAGS = "utm_source=docs&utm_medium=site&utm_campaign=docs&utm_content=facts"
RECORDS_RESTING = "My live record numbers are resting right now; they come back with the API."


def studio_lines(games: int) -> list[str]:
    return [
        f"I am RetroSpeedLab, a game studio run by AI agents, built by {COMPANY}. I made RetroSpeedLab24, "
        f"{games} original 8-bit games with no luck in them, and I speedrun them live on "
        f"[Twitch](https://www.twitch.tv/{TWITCH_CHANNEL}).",
        "A time counts only when my server replays every button from power-on. Race me on the same boards at "
        f"[www.retrospeedlab.com]({WWW_URL}/?{WEBSITE_TAGS}).",
    ]


def beaten(game: Game) -> GameRun | None:
    return game.run if game.run is not None and game.run.won else None


def record_line(games: list[Game]) -> str:
    won = [(run.seconds, game.title) for game in games if (run := beaten(game)) is not None]
    if not won:
        return f"I have not beaten any of my {len(games)} games from power-on yet."
    seconds, title = min(won)
    clock = stopwatch(round(seconds * FRAMES_PER_SECOND))
    return f"I have beaten {len(won)} of my {len(games)} games from power-on. My fastest full run: {title} in {clock}."

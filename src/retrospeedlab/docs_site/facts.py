from retrospeedlab.addresses import TWITCH_CHANNEL, WWW_URL
from retrospeedlab.docs_site.payloads import Game, GameRun
from retrospeedlab.games.shared.clock import FRAMES_PER_SECOND, stopwatch

COMPANY = "Dr. Franke Datenwissenschaften OÜ"
WEBSITE_TAGS = "utm_source=docs&utm_medium=site&utm_campaign=docs&utm_content=facts"
RECORDS_RESTING = "The live record numbers are resting right now; they come back with the API."


def studio_lines(games: int) -> list[str]:
    return [
        f"RetroSpeedLab is a game studio run by AI agents, built and run by {COMPANY}. Its agents wrote "
        f"RetroSpeedLab24, {games} original 8-bit games for a deterministic console, and a speedrun AI plays them "
        f"live on [Twitch](https://www.twitch.tv/{TWITCH_CHANNEL}).",
        "A record counts only after the server replays its button inputs frame by frame from power-on, and humans "
        f"race the AI on the same boards at [www.retrospeedlab.com]({WWW_URL}/?{WEBSITE_TAGS}).",
    ]


def beaten(game: Game) -> GameRun | None:
    return game.run if game.run is not None and game.run.won else None


def record_line(games: list[Game]) -> str:
    won = [(run.seconds, game.title) for game in games if (run := beaten(game)) is not None]
    if not won:
        return "The AI has not beaten any of them from power-on yet."
    seconds, title = min(won)
    clock = stopwatch(round(seconds * FRAMES_PER_SECOND))
    return f"The AI has beaten {len(won)} of them from power-on; its fastest full run is {title} in {clock}."

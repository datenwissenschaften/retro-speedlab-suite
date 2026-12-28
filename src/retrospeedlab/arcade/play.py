from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.engine.cartridge import FRAME_RATE
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.ghost import NO_DEATHS, Attempt, Deaths
from retrospeedlab.engine.player import Progress
from retrospeedlab.engine.player import play as play_cartridge
from retrospeedlab.engine.unlocks import UnlockFile

SAVE_FILE = Path.home() / ".lab24" / "unlocked.json"

app = typer.Typer()


class DesktopPage:
    def __init__(self, save: UnlockFile) -> None:
        self.save = save
        self.mouse = True

    def announce(self, progress: Progress) -> None:
        if progress.endless:
            logger.info(f"{progress.cartridge} endless: {progress.level} levels cleared")
            return
        reached = "won" if progress.won else f"reached level {progress.level + 1}"
        logger.info(f"{progress.cartridge} {reached} after {len(progress.inputs) / FRAME_RATE:.2f} s")

    def restart_requested(self) -> bool:
        return False

    def pause_requested(self) -> bool:
        return False

    def unlocked(self, slug: str) -> bool:
        return self.save.unlocked(slug)

    def unlock(self, slug: str) -> None:
        self.save.unlock(slug)
        logger.info(f"{slug} unlocked its endless mode in {self.save.path}")

    def ghost(self) -> bytes:
        return b""

    def deaths(self) -> Deaths:
        return NO_DEATHS

    def attempted(self, attempt: Attempt) -> None:
        ended = "went down" if attempt.died else "won"
        logger.info(f"{attempt.cartridge} {ended} on level {attempt.level + 1} at ({attempt.x}, {attempt.y})")

    def muted(self) -> bool:
        return False

    def mute(self, muted: bool) -> None:
        logger.info(f"Music {'off' if muted else 'on'} until the player closes")

    def take(self) -> str | None:
        return None


@app.command()
def play(slug: str) -> None:
    play_cartridge(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, slug), DesktopPage(UnlockFile(SAVE_FILE)))


if __name__ == "__main__":
    app()

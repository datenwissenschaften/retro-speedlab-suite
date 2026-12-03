from retrospeedlab.arcade.play import SAVE_FILE, DesktopPage
from retrospeedlab.engine.collection import GAMES_COLLECTION
from retrospeedlab.engine.player import play
from retrospeedlab.engine.unlocks import UnlockFile

COLLECTION = GAMES_COLLECTION

if __name__ == "__main__":
    play(COLLECTION, "retrospeedlab.games.zenith_rush.cartridge", DesktopPage(UnlockFile(SAVE_FILE)))

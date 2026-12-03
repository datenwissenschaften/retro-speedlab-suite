from sqlalchemy.orm import Session

from ..games.collection import board_line
from ..games.runs import stored_run
from ..highscores.board import place_of
from ..highscores.model import FRAME_RATE, Highscore
from ..share.facts import run_key
from ..tech_stack.model import CollectionGame
from .model import PersonalBest, Player
from .store import player_runs


def personal_best(session: Session, game: CollectionGame, highscore: Highscore) -> PersonalBest:
    return PersonalBest(
        game=game.slug,
        title=game.title,
        version=highscore.version,
        frames=highscore.frames,
        seconds=highscore.frames / FRAME_RATE,
        place=place_of(session, highscore, stored_run(session, game)),
        run=run_key(highscore),
    )


def personal_bests(session: Session, player: Player, games: list[CollectionGame]) -> list[PersonalBest]:
    runs = {(highscore.game, board_line(highscore.version)): highscore for highscore in player_runs(session, player)}
    lines = [(game, (game.slug, board_line(game.version))) for game in games]
    return [personal_best(session, game, runs[line]) for game, line in lines if line in runs]

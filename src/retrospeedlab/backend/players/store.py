from secrets import token_hex

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import utc_now
from ..ghosts.store import unlinked_attempts
from ..highscores.discord_login import DiscordPlayer
from ..highscores.model import Highscore
from ..lakehouse.outbox import HIGHSCORES, publish
from ..lakehouse.payloads import highscore_payload
from ..ratings.store import unlinked_ratings
from ..seasons.archive import played_archives, rebuilt_archives
from ..seasons.model import SeasonRun
from .model import ANONYMOUS, Player, PlayerChoices

DETACHED = "detached-"
DETACHED_BYTES = 8


def player_of(session: Session, discord_id: str) -> Player | None:
    return session.scalars(select(Player).where(Player.discord_id == discord_id)).one_or_none()


def player_runs(session: Session, player: Player) -> list[Highscore]:
    return list(session.scalars(select(Highscore).where(Highscore.discord_id == player.discord_id)))


def season_runs(session: Session, player: Player) -> list[SeasonRun]:
    return list(session.scalars(select(SeasonRun).where(SeasonRun.discord_id == player.discord_id)))


def republished(session: Session, highscores: list[Highscore]) -> None:
    session.flush()
    for highscore in highscores:
        publish(session, HIGHSCORES, str(highscore.id), highscore_payload(highscore))
    session.commit()


def renamed_runs(session: Session, player: Player) -> None:
    changed = [highscore for highscore in player_runs(session, player) if highscore.name != player.board_name]
    for run in [*changed, *season_runs(session, player)]:
        run.name = player.board_name
    republished(session, changed)


def signed_up(session: Session, discord: DiscordPlayer) -> Player:
    player = player_of(session, discord.discord_id)
    if player is None:
        named = session.scalars(select(Highscore.id).where(Highscore.discord_id == discord.discord_id)).first()
        player = Player(discord_id=discord.discord_id, show_name=named is not None, analytics=False)
        session.add(player)
    player.name, player.avatar, player.last_seen = discord.name, discord.avatar, utc_now()
    renamed_runs(session, player)
    return player


def chosen(session: Session, player: Player, choices: PlayerChoices) -> None:
    archives = played_archives(session, player.discord_id) if player.show_name and not choices.show_name else []
    player.show_name, player.analytics = choices.show_name, choices.analytics
    renamed_runs(session, player)
    rebuilt_archives(session, archives)
    session.commit()


def forgotten(session: Session, player: Player) -> None:
    archives = played_archives(session, player.discord_id)
    detached_id = f"{DETACHED}{token_hex(DETACHED_BYTES)}"
    highscores = player_runs(session, player)
    for run in [*highscores, *season_runs(session, player)]:
        run.discord_id, run.name = detached_id, ANONYMOUS
    unlinked_attempts(session, player)
    unlinked_ratings(session, player)
    session.delete(player)
    republished(session, highscores)
    rebuilt_archives(session, archives)
    session.commit()

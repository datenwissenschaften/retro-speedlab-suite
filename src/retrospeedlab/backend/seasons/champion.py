from collections import Counter
from dataclasses import dataclass
from math import inf

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import as_utc
from ..games.collection import board_line
from ..players.store import DETACHED
from .archive import archived_boards, archived_seasons
from .boards import VerifiedRow, verified_rows
from .model import SeasonTheme
from .periods import named_season


@dataclass(frozen=True, slots=True)
class Champion:
    discord_id: str
    name: str
    titles: list[str]
    boards: int


def board_winner(rows: list[VerifiedRow], slug: str, version: str) -> VerifiedRow | None:
    line = board_line(version)
    played = [
        row
        for row in rows
        if row.game == slug and board_line(row.version) == line and not row.discord_id.startswith(DETACHED)
    ]
    return min(played, key=lambda row: (row.frames, as_utc(row.set_at)), default=None)


def season_champion(session: Session, season: str) -> Champion | None:
    boards, rows = archived_boards(session, season), verified_rows(session, named_season(season))
    won = [(board, board_winner(rows, board.game, board.version)) for board in boards]
    winners = [(board, row) for board, row in won if row is not None]
    if not winners:
        return None
    wins = Counter(row.discord_id for _, row in winners)
    first_win: dict[str, float] = {}
    for _, row in winners:
        first_win[row.discord_id] = min(first_win.get(row.discord_id, inf), as_utc(row.set_at).timestamp())
    best = max(wins, key=lambda discord_id: (wins[discord_id], -first_win[discord_id]))
    titles = [board.title for board, row in winners if row.discord_id == best]
    name = next(row.name for _, row in winners if row.discord_id == best)
    return Champion(best, name, titles, len(boards))


def theme_to_pick(session: Session, discord_id: str) -> str | None:
    seasons = archived_seasons(session)
    if not seasons or session.scalar(select(SeasonTheme.id).where(SeasonTheme.season == seasons[0])) is not None:
        return None
    champion = season_champion(session, seasons[0])
    return seasons[0] if champion is not None and champion.discord_id == discord_id else None

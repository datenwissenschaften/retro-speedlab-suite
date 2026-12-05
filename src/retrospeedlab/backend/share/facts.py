import hashlib
import math
import re
from dataclasses import dataclass
from secrets import compare_digest
from urllib.parse import urlencode

from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import GAMES_URL, WWW_URL

from ..games.collection import board_line
from ..games.model import run_summary
from ..games.runs import stored_run
from ..highscores.board import AI_NAME, TOP_PLACES, ai_record, line_versions, place_of
from ..highscores.model import FRAME_RATE, Highscore
from ..narration.facts import FLOAT_TOLERANCE, HUNDREDTHS_PER_SECOND, clock
from ..tech_stack.model import CollectionGame
from .card import Card

SITE = "retrospeedlab.com"
DIGEST_LENGTH = 16
RUN = re.compile(rf"(\d+)-([0-9a-f]{{{DIGEST_LENGTH}}})")
REPLAYED = "Every time replays from power-on"
SERVER_REPLAYED = "Replayed by the server"
UTM_SOURCE = "share"
UTM_MEDIUM = "social"
RUN_CARD = "run"
HIGHSCORE_CARD = "highscore"
RECORD_CARD = "record"


@dataclass(frozen=True, slots=True)
class Shared:
    card: Card
    title: str
    description: str
    link: str


@dataclass(frozen=True, slots=True)
class Versus:
    verdict: str
    detail: str
    ai_frames: int | None


def shared_link(page: str, campaign: str, card: str) -> str:
    tags = {"utm_source": UTM_SOURCE, "utm_medium": UTM_MEDIUM, "utm_campaign": campaign, "utm_content": card}
    return f"{page}?{urlencode(tags)}"


def game_link(game: CollectionGame, card: str) -> str:
    return shared_link(f"{GAMES_URL}/{game.slug}/", f"game-{game.slug}", card)


def run_key(highscore: Highscore) -> str:
    return f"{highscore.id}-{hashlib.sha256(highscore.inputs).hexdigest()[:DIGEST_LENGTH]}"


def gap(first: float, second: float) -> str:
    hundredths = [math.floor(seconds * HUNDREDTHS_PER_SECOND + FLOAT_TOLERANCE) for seconds in (first, second)]
    return f"{abs(hundredths[0] - hundredths[1]) / HUNDREDTHS_PER_SECOND:.2f} s"


def plural(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def record_verdict(ai_frames: int, humans: list[int]) -> str:
    ahead = [frames for frames in humans if frames < ai_frames]
    if ahead:
        return f"{plural(len(ahead), 'human')} beat the AI"
    if not humans:
        return "No human has beaten it yet"
    if humans[0] == ai_frames:
        return "Tied with the fastest human"
    return f"Leads humans by {gap(humans[0] / FRAME_RATE, ai_frames / FRAME_RATE)}"


def record(session: Session, game: CollectionGame) -> Shared | None:
    speedrun = stored_run(session, game)
    if speedrun is None:
        return None
    query = select(Highscore.frames).where(
        Highscore.game == game.slug, Highscore.version.in_(line_versions(session, game.slug, game.version))
    )
    humans = sorted(session.scalars(query).all())
    detail = f"Fastest human {clock(humans[0] / FRAME_RATE)}" if humans else "Be the first human to beat it"
    time = clock(speedrun.seconds)
    if speedrun.won:
        kicker, verdict = "AI RECORD", record_verdict(speedrun.frames, humans)
        title = f"The AI's record on {game.title}: {time}"
    else:
        summary = run_summary(speedrun)
        kicker, verdict = "AI RUN IN PROGRESS", f"{summary.levels_cleared} of {summary.levels} levels cleared"
        title = f"The AI's run on {game.title}: {verdict}"
    card = Card(kicker, game.title, AI_NAME, time, verdict, detail, f"V{game.version} - {REPLAYED}", SITE)
    description = f"{verdict}. {detail}. {REPLAYED}, verified frame by frame."
    return Shared(card, title, description, shared_link(f"{WWW_URL}/boards", f"record-{game.slug}", RECORD_CARD))


def shared_highscore(session: Session, game: CollectionGame, run: str) -> Highscore | None:
    matched = RUN.fullmatch(run)
    if matched is None:
        return None
    highscore = session.get(Highscore, int(matched[1]))
    if highscore is None or highscore.game != game.slug or not compare_digest(run_key(highscore), run):
        return None
    return highscore


def versus_ai(frames: int, ai_frames: int) -> str:
    if frames == ai_frames:
        return "Tied with the AI"
    difference = gap(frames / FRAME_RATE, ai_frames / FRAME_RATE)
    return f"Beat the AI by {difference}" if frames < ai_frames else f"{difference} behind the AI"


def versus_current_ai(session: Session, game: CollectionGame, version: str, frames: int) -> Versus:
    if board_line(version) != board_line(game.version):
        return Versus(f"Set on V{version}", f"The board is now on V{board_line(game.version)}", None)
    ai = ai_record(stored_run(session, game))
    if ai is None:
        return Versus("The AI has not won this version yet", "Race it before the AI does", None)
    return Versus(versus_ai(frames, ai.frames), f"AI record {clock(ai.seconds)}", ai.frames)


def human_facts(session: Session, game: CollectionGame, highscore: Highscore) -> tuple[str, str, str]:
    versus = versus_current_ai(session, game, highscore.version, highscore.frames)
    if board_line(highscore.version) != board_line(game.version):
        return "HIGHSCORE", versus.verdict, versus.detail
    place = place_of(session, highscore, stored_run(session, game))
    kicker = f"HIGHSCORE - #{place} ON THE BOARD" if place <= TOP_PLACES else "HIGHSCORE"
    return kicker, versus.verdict, versus.detail


def boast(title: str, frames: int, ai_frames: int | None) -> str:
    if ai_frames is None:
        return f"I won {title} in {clock(frames / FRAME_RATE)}"
    if frames == ai_frames:
        return f"I tied the AI on {title}"
    difference = gap(frames / FRAME_RATE, ai_frames / FRAME_RATE)
    return (
        f"I beat the AI by {difference} on {title}"
        if frames < ai_frames
        else f"I'm {difference} behind the AI on {title}"
    )


def shared_run(session: Session, game: CollectionGame, version: str, frames: int) -> Shared:
    versus = versus_current_ai(session, game, version, frames)
    time = clock(frames / FRAME_RATE)
    footer = f"V{version} - {SERVER_REPLAYED}"
    card = Card("VERIFIED HUMAN RUN", game.title, "Human player", time, versus.verdict, versus.detail, footer, SITE)
    description = f"{versus.verdict}. {versus.detail}. {REPLAYED}. Race the AI yourself."
    return Shared(card, boast(game.title, frames, versus.ai_frames), description, game_link(game, RUN_CARD))


def highscore(session: Session, game: CollectionGame, run: str) -> Shared | None:
    found = shared_highscore(session, game, run)
    if found is None:
        return None
    kicker, verdict, detail = human_facts(session, game, found)
    time = clock(found.frames / FRAME_RATE)
    footer = f"V{found.version} - {SERVER_REPLAYED}"
    card = Card(kicker, game.title, found.name, time, verdict, detail, footer, SITE)
    description = f"{verdict}. {detail}. {REPLAYED}. Race the AI yourself."
    return Shared(card, f"{found.name} won {game.title} in {time}", description, game_link(game, HIGHSCORE_CARD))

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import GAMES_URL, WWW_URL

from ..database import as_utc
from ..games import collection
from ..highscores.board import line_versions
from ..highscores.model import FRAME_RATE, Highscore
from ..lab_runs.model import LabRun
from ..lab_runs.progress import stamp_time
from ..live.speedrun import Game, HistoryPoint, Speedrun
from ..narration.facts import clock

LEVEL, BEST, RUN, CLOSER, LAB, HUMANS, RIVALRY = "level", "best", "run", "closer", "lab", "humans", "rivalry"
COUNTED = {LEVEL: "new level", BEST: "new best"}
LEAD_INS = {LEVEL: "", BEST: "new best, "}
DEPLOYED = "deployed"
PROGRESS_PAGE = f"{WWW_URL}/progress"


@dataclass(slots=True, frozen=True)
class Section:
    kind: str
    line: str
    link: str


@dataclass(slots=True, frozen=True)
class Day:
    run: Speedrun
    milestones: list[dict[str, str]]
    lab_runs: list[LabRun]
    human_bests: list[Highscore]
    best_human: Highscore | None
    since: datetime


def run_change(history: list[HistoryPoint], since: datetime) -> float | None:
    before = [point for point in history if point.at <= since]
    if not before or history[-1].at <= since:
        return None
    return history[-1].seconds - before[-1].seconds


def counted(count: int, thing: str) -> str:
    return f"{count} {thing}" if count == 1 else f"{count} {thing}s"


def game_page(slug: str) -> str:
    return f"{GAMES_URL}/{slug}/"


def game_title(slug: str) -> str:
    return {game.slug: game.title for game in collection.COLLECTION.games}[slug]


def todays(day: Day, kind: str) -> list[str]:
    return [
        milestone["text"]
        for milestone in day.milestones
        if milestone["kind"] == kind and datetime.fromisoformat(milestone["at"]) > day.since
    ]


def milestone_section(day: Day, kind: str) -> Section | None:
    texts = todays(day, kind)
    if not texts:
        return None
    latest = texts[-1]
    said = (
        f"{LEAD_INS[kind]}{latest}"
        if len(texts) == 1
        else f"{counted(len(texts), COUNTED[kind])}, the latest: {latest}"
    )
    return Section(kind, f"{day.run.game.title}: {said}", PROGRESS_PAGE)


def closer_section(day: Day) -> Section | None:
    texts = todays(day, CLOSER)
    return Section(CLOSER, f"{day.run.game.title}, closest yet: {texts[-1]}", PROGRESS_PAGE) if texts else None


def run_section(day: Day) -> Section | None:
    change = run_change(day.run.history, day.since)
    if not change:
        return None
    moved = f"got {-change:.2f} s faster" if change < 0 else f"reached {change:.2f} s further"
    return Section(RUN, f"{day.run.game.title}: the proven run {moved} than yesterday", PROGRESS_PAGE)


def lab_section(day: Day) -> Section | None:
    runs = [run for run in day.lab_runs if stamp_time(run.stamp) > day.since]
    if not runs:
        return None
    shipped = sum(run.outcome == DEPLOYED for run in runs)
    result = f"{counted(shipped, 'change')} shipped" if shipped else "nothing shipped yet"
    return Section(LAB, f"{counted(len(runs), 'lab run')} on {day.run.game.title}, {result}", PROGRESS_PAGE)


def humans_section(day: Day) -> Section | None:
    if not day.human_bests:
        return None
    latest = max(day.human_bests, key=lambda best: as_utc(best.set_at))
    line = (
        f"{counted(len(day.human_bests), 'new human best')}, the latest on {game_title(latest.game)} "
        f"in {clock(latest.frames / FRAME_RATE)}"
    )
    return Section(HUMANS, line, game_page(latest.game))


def rivalry_section(day: Day) -> Section | None:
    best, run = day.best_human, day.run
    if best is None or not run.won:
        return None
    gap = (best.frames - run.frames) / FRAME_RATE
    side = f"{gap:.2f} s behind the AI" if gap > 0 else f"{-gap:.2f} s ahead of the AI"
    line = f"{run.game.title}: the best human run is {clock(best.frames / FRAME_RATE)}, {side}"
    return Section(RIVALRY, line, game_page(run.game.id))


def day_sections(day: Day) -> list[Section]:
    found = (
        milestone_section(day, LEVEL),
        milestone_section(day, BEST),
        run_section(day),
        closer_section(day),
        lab_section(day),
        humans_section(day),
        rivalry_section(day),
    )
    return [section for section in found if section is not None]


def human_bests(session: Session, since: datetime) -> list[Highscore]:
    return list(session.scalars(select(Highscore).where(Highscore.set_at > since)))


def best_human(session: Session, game: Game) -> Highscore | None:
    versions = line_versions(session, game.id, game.version)
    fastest = select(Highscore).where(Highscore.game == game.id, Highscore.version.in_(versions))
    return session.scalars(fastest.order_by(Highscore.frames).limit(1)).one_or_none()


def facts_of(sections: list[Section]) -> str:
    return "\n".join(sorted(section.line for section in sections))


def nothing_new(sections: list[Section], last_facts: str | None) -> bool:
    return not sections or facts_of(sections) == last_facts


def chat_line(sections: list[Section]) -> str:
    return f"📅 Today: {' · '.join(section.line for section in sections)}. More: {sections[0].link}"

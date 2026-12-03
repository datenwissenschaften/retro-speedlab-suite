from dataclasses import dataclass, replace

import httpx
from loguru import logger

from ..lab_runs.model import LabRun, LabRunProgress
from ..narration.line import writing_limit
from ..reports.model import Report
from .post import Announcement, announce
from .settings import DiscordSettings
from .writer import one_line, written

POST_LIMIT = 600
SYSTEM = f"""You write a post for the lab channel of the RetroSpeedLab Discord server, where viewers follow an AI \
that speedruns 8-bit games designed by an AI. When the speedrun search gets stuck, Claude Code works on \
the game's speedrun code in a lab run of up to 45 minutes, and a change ships only when the checks pass and the run \
still replays. \
Read the facts about one lab run and write 2 to 4 sentences on one line, at most {writing_limit(POST_LIMIT)} \
characters: what Claude did and found, and what it means for the run.
Rules:
- Use only the facts. Never invent anything; copy every number exactly as the facts write it.
- Never mention RAM addresses, hex numbers, file names, code identifiers, commands, prompts, keys or secrets.
- Plain words for viewers. No hype, no jokes, no slang, no exclamation marks.
- Plain text only: no markdown, bullets, quotes, hashtags, links or emojis.
- Reply with the post only."""


@dataclass(slots=True, frozen=True)
class LabPost:
    announcement: Announcement
    facts: str


def progress_text(progress: LabRunProgress) -> str:
    if not progress.progressed or progress.hours is None:
        return "The search was still stuck when the next lab run started."
    later = f"The search moved on {progress.hours:.1f} h later"
    if progress.seconds > 0:
        return f"{later} and reached {progress.seconds:.2f} s further."
    if progress.seconds < 0:
        return f"{later} and ran {-progress.seconds:.2f} s faster."
    return f"{later}."


DEPLOYED = "deployed"
REJECTED = "rejected"
OUTCOMES = {
    DEPLOYED: (
        "🧪 The lab opened a pull request",
        "The change passed every check, and its pull request merges once CI passes.",
    ),
    "notes": ("📝 The lab studied the game", "It saved its findings to the notes for the next run."),
    REJECTED: ("🔁 The lab's change was rejected", "It failed the checks, so the proven run stays as it was."),
}


def report_facts(report: Report | None) -> list[str]:
    if report is None:
        return ["The lab's report is not published yet."]
    return [f"Report headline: {report.headline}", *(f"Report: {line}" for line in report.lines)]


def finished(settings: DiscordSettings, run: LabRun, report: Report | None, link: str) -> LabPost:
    title, result = OUTCOMES[run.outcome]
    work = (
        f"Claude Code worked {run.minutes:.0f} min, handed out {run.subagents} subagent tasks and made "
        f"{run.commits} commits."
    )
    role = settings.lab_role if run.outcome == DEPLOYED else None
    announcement = Announcement(settings.lab_channel, role, title, f"{work} {result}", link)
    return LabPost(announcement, "\n".join([work, f"Outcome: {result}", *report_facts(report)]))


def followed_up(
    settings: DiscordSettings, run: LabRun, progress: LabRunProgress, report: Report | None, link: str
) -> LabPost:
    title = f"📈 Did the change of {run.stamp} work?"
    announcement = Announcement(settings.lab_channel, settings.lab_role, title, progress_text(progress), link)
    known = [
        "This post follows up an earlier lab run whose change shipped to the search.",
        f"What the search did after it: {progress_text(progress)}",
        *report_facts(report),
    ]
    return LabPost(announcement, "\n".join(known))


async def announce_all(settings: DiscordSettings, openrouter: dict[str, str] | None, posts: list[LabPost]) -> None:
    for lab_post in posts:
        facts = lab_post.facts
        text = await written(openrouter, SYSTEM, facts, one_line(facts, POST_LIMIT), lab_post.announcement.text)
        try:
            await announce(settings.token, replace(lab_post.announcement, text=text))
        except httpx.HTTPError as error:
            logger.error(f"Discord: {lab_post.announcement.title} was not posted: {error!r}")

import asyncio

import httpx
from cachetools import LRUCache, TTLCache
from pydantic import BaseModel

from ..lakehouse.live import PolicyPulse
from ..narration.line import refuse, validated_line, writing_limit
from ..narration.openrouter import complete
from ..narration.retry import refusal_retry
from .model import LabRun

RECENT_RUNS = 20
INSIGHT_LINES = 3
RELEASE_LINES = 1
RELEASE_TASK = "The last sentence says how the newest PPO training run of the policy is doing."
LINE_LIMIT = 170
MINUTES_PER_HOUR = 60
COLLECTION_GAMES = 24
FAILURE_SECONDS = 5 * 60
SYSTEM = """You explain the numbers of an AI lab on the website of an AI that speedruns 8-bit games designed by \
an AI. When the speedrun search gets stuck, Claude Code works on the game's speedrun code in a lab run of up to 45 \
minutes, and a change ships only when the checks pass and the run still replays. Read the facts and write exactly \
{count} sentences, one per line, each at most {line} characters: how much the lab has done, how often its work \
ships, and whether the search moves on more often after a deployed change than after a run that only added notes. \
{release}
Rules:
- Use only the facts. Never invent anything; copy every number exactly as the facts write it.
- Professional, concise and precise. No jokes, no slang, no exclamation marks.
- Plain text only: no markdown, bullets, numbering, quotes, hashtags, links or emojis.
- Reply with the {count} lines only."""


class Insight(BaseModel):
    runs: int
    lines: list[str]


Key = tuple[str, int, str, str | None]
cache: LRUCache[Key, Insight] = LRUCache(maxsize=COLLECTION_GAMES)
failures: TTLCache[Key, httpx.HTTPError | ValueError] = TTLCache(maxsize=COLLECTION_GAMES, ttl=FAILURE_SECONDS)
writing = asyncio.Lock()


def percent(part: int, whole: int) -> int:
    return round(100 * part / whole)


def progress_fact(runs: list[LabRun], outcome: str, after: str) -> list[str]:
    measured = [run.progress for run in runs if run.outcome == outcome and run.progress is not None]
    if not measured:
        return []
    progressed = sum(progress.progressed for progress in measured)
    return [
        f"After {after}, the search progressed before the next lab run in {progressed} of {len(measured)} "
        f"measured runs ({percent(progressed, len(measured))}%)."
    ]


def release_facts(policy: PolicyPulse | None) -> list[str]:
    if policy is None:
        return []
    return [
        f"The newest PPO training run of the policy is at round {policy.round} with a reward of {policy.reward:.1f} "
        f"per episode, after {policy.rounds_last_hour} rounds in the last hour."
    ]


def facts(runs: list[LabRun], policy: PolicyPulse | None) -> str:
    deployed = [run for run in runs if run.outcome == "deployed"]
    recent = runs[:RECENT_RUNS]
    recent_deployed = sum(run.outcome == "deployed" for run in recent)
    hours = sum(run.minutes for run in runs) / MINUTES_PER_HOUR
    return "\n".join(
        [
            *progress_fact(runs, "deployed", "a deployed change"),
            *progress_fact(runs, "notes", "a run that only added notes"),
            f"Lab runs so far: {len(runs)}.",
            f"Runs whose change was deployed to the search: {len(deployed)} ({percent(len(deployed), len(runs))}%).",
            f"Runs that only added notes and findings: {sum(run.outcome == 'notes' for run in runs)}.",
            f"Runs rejected by the checks: {sum(run.outcome == 'rejected' for run in runs)}.",
            f"Of the last {len(recent)} runs, {recent_deployed} were deployed "
            f"({percent(recent_deployed, len(recent))}%).",
            f"Time Claude Code worked: {hours:.1f} hours, {sum(run.minutes for run in runs) / len(runs):.1f} minutes "
            "per run.",
            f"Tasks handed to subagents: {sum(run.subagents for run in runs)}.",
            f"Model turns: {sum(run.turns for run in runs)}.",
            *release_facts(policy),
        ]
    )


@refusal_retry
async def write_insight(openrouter: dict[str, str], runs: list[LabRun], policy: PolicyPulse | None) -> Insight:
    known = facts(runs, policy)
    released = bool(release_facts(policy))
    count = INSIGHT_LINES + RELEASE_LINES if released else INSIGHT_LINES
    system = SYSTEM.format(count=count, line=writing_limit(LINE_LIMIT), release=RELEASE_TASK if released else "")
    lines = [line for line in (await complete(openrouter, system, known)).splitlines() if line.strip()]
    if len(lines) != count:
        refuse(f"The model did not write {count} lines", "\n".join(lines))
    return Insight(runs=len(runs), lines=[validated_line(line, known, LINE_LIMIT) for line in lines])


async def insight(openrouter: dict[str, str], runs: list[LabRun], policy: PolicyPulse | None) -> Insight:
    key = (runs[0].game, len(runs), runs[0].stamp, None if policy is None else policy.run)
    if (written := cache.get(key)) is not None:
        return written
    async with writing:
        if (failed := failures.get(key)) is not None:
            raise failed
        if (written := cache.get(key)) is not None:
            return written
        try:
            written = await write_insight(openrouter, runs, policy)
        except (httpx.HTTPError, ValueError) as error:
            failures[key] = error
            raise
        cache[key] = written
        return written

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

import httpx
from cachetools import TTLCache, cached
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..alerts.ci import SUCCESS, CiRun
from ..discord.presence import BotPresence
from ..live.overlay import OverlayBoard
from ..oauth.session import OAuthSession
from .model import Frozen
from .system import HostSystem, SystemReport

Status = Literal["ok", "failed", "unknown"]
NO_SIGNAL = "the backend has no signal for it"
# the overlay beats every few seconds, so three quiet minutes mean nothing is heard from the OBS host
OVERLAY_HEARD = timedelta(minutes=3)
BACKUP_JOB = "backup.sh"
CERTIFICATES_TIMER = "wildcard-certs"
TIMER_SUCCESS = "success"
RDAP_URL = "https://rdap.verisign.com/com/v1/domain/{domain}"
RDAP_TIMEOUT_SECONDS = 5.0
RENEW_WITHIN = timedelta(days=30)
REGISTRARS = {"Spaceship": "retrospeedlab.com", "GoDaddy": "datenwissenschaften.com"}
REGISTRY_CACHE: TTLCache[str, datetime] = TTLCache(maxsize=len(REGISTRARS), ttl=timedelta(days=1).total_seconds())
ROLES = {
    "Twitch": "the live stream, its chat and channel points",
    "Discord": "the community server, the bot and the owner's decisions",
    "GitHub": "the code, CI and the source of every deploy",
    "OBS host": "the rented machine that streams the overlay to Twitch",
    "Dropbox": "the target of the nightly restic backup",
    "Let's Encrypt": "the TLS certificates, the wildcard ones renewed by a timer on mado",
    "Spaceship": f"the registrar of {REGISTRARS['Spaceship']}",
    "GoDaddy": f"the registrar of {REGISTRARS['GoDaddy']}",
    "Anthropic": "Claude for the lab and the maintainer",
    "OpenRouter": "the language models of the commentary, answers and recaps",
    "Bluesky": "the autopublished posts",
    "YouTube": "the Shorts",
    "itch.io": "the releases of the game pack",
    "Ko-fi": "the donations",
    "Restream": "the stream's copies to other platforms",
    "StreamElements": "the stream's chat and support events",
}


class External(Frozen):
    name: str
    role: str
    status: Status
    detail: str


def external(name: str, status: Status, detail: str) -> External:
    return External(name=name, role=ROLES[name], status=status, detail=detail)


@dataclass(frozen=True, slots=True)
class Signals:
    twitch: OAuthSession | None
    discord: BotPresence | None
    overlay: OverlayBoard


def twitch(session: OAuthSession | None) -> External:
    if session is None:
        return external("Twitch", "unknown", "the backend has no Twitch connection configured")
    if session.connected:
        return external("Twitch", "ok", "the backend holds a live Twitch token")
    return external("Twitch", "failed", "the backend holds no live Twitch token")


def discord(presence: BotPresence | None) -> External:
    if presence is None:
        return external("Discord", "unknown", "the backend has no Discord bot configured")
    if presence.online:
        return external("Discord", "ok", "the bot is online")
    return external("Discord", "failed", "the bot is offline")


def obs_host(overlay: OverlayBoard, now: datetime) -> External:
    heard = [received for received in overlay.received() if now - received.at < OVERLAY_HEARD]
    if not heard:
        return external("OBS host", "unknown", "the stream overlay has not reported in three minutes")
    if any(received.beat.on_air for received in heard):
        return external("OBS host", "ok", "the stream is on air")
    return external("OBS host", "failed", "the stream overlay runs, but the stream is off air")


def github(session: Session) -> External:
    runs = list(session.scalars(select(CiRun)))
    failing = [f"{run.repository} {run.workflow}" for run in runs if run.conclusion != SUCCESS]
    if not runs:
        return external("GitHub", "unknown", "no CI run on main has arrived yet")
    if failing:
        return external("GitHub", "failed", f"CI fails on main: {', '.join(failing)}")
    return external("GitHub", "ok", "CI passes on main")


def dropbox(reports: list[SystemReport]) -> External:
    backups = [job for report in reports for job in report.jobs if job.name == BACKUP_JOB and job.failed is not None]
    if not backups:
        return external("Dropbox", "unknown", "no server reports a logged nightly backup")
    last = backups[0]
    when = "" if last.last_run is None else f" on {last.last_run:%Y-%m-%d}"
    if last.failed:
        return external("Dropbox", "failed", f"the last nightly backup failed{when}")
    return external("Dropbox", "ok", f"the last nightly backup finished{when}")


def lets_encrypt(reports: list[SystemReport]) -> External:
    renewals = [timer for report in reports for timer in report.timers if timer.name == CERTIFICATES_TIMER]
    if not renewals or renewals[0].last_run is None:
        return external("Let's Encrypt", "unknown", "no server reports a wildcard certificate renewal")
    renewal = renewals[0]
    if renewal.result != TIMER_SUCCESS:
        return external("Let's Encrypt", "failed", f"the last renewal ended with {renewal.result}")
    return external("Let's Encrypt", "ok", f"the last renewal succeeded on {renewal.last_run:%Y-%m-%d}")


@cached(REGISTRY_CACHE)
def expires(domain: str) -> datetime:
    response = httpx.get(RDAP_URL.format(domain=domain), timeout=RDAP_TIMEOUT_SECONDS).raise_for_status()
    events = response.json()["events"]
    return datetime.fromisoformat(next(event["eventDate"] for event in events if event["eventAction"] == "expiration"))


def registrar(name: str, now: datetime) -> External:
    domain = REGISTRARS[name]
    try:
        expiry = expires(domain)
    except httpx.HTTPError as error:
        logger.warning(f"Admin: the registry did not say when {domain} expires: {error!r}")
        return external(name, "unknown", f"the registry did not say when {domain} expires")
    status: Status = "failed" if expiry - now < RENEW_WITHIN else "ok"
    return external(name, status, f"{domain} expires on {expiry:%Y-%m-%d}")


def external_services(signals: Signals, session: Session, now: datetime) -> list[External]:
    reports = [SystemReport.model_validate(host.report) for host in session.scalars(select(HostSystem))]
    known = [
        twitch(signals.twitch),
        discord(signals.discord),
        github(session),
        obs_host(signals.overlay, now),
        dropbox(reports),
        lets_encrypt(reports),
        *[registrar(name, now) for name in REGISTRARS],
    ]
    listed = {service.name for service in known}
    return [*known, *[external(name, "unknown", NO_SIGNAL) for name in ROLES if name not in listed]]

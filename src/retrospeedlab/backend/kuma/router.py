from hmac import compare_digest
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Query, status
from loguru import logger
from pydantic import BaseModel

from retrospeedlab.uptime import DOWN, monitor_name

from ..alerts.bugsink import BugsinkAlerts
from ..alerts.finding import finding
from ..alerts.rules import ALERTS
from ..database import utc_now

UP = 1
# The steward works only on RetroSpeedLab, so another project's monitor on the shared Uptime Kuma is never its alert.
STATUS_PAGE_PREFIX = "retrospeedlab - "
DOMAIN = "retrospeedlab.com"
PUSH = "push"
OPS_HOSTS = frozenset(
    f"{name}.datenwissenschaften.com" for name in ("speedlab", "coverage", "bugs", "tracking", "uptime")
)


class Heartbeat(BaseModel):
    status: int
    msg: str


class Monitor(BaseModel):
    name: str
    type: str
    url: str | None
    hostname: str | None


def ours_host(host: str) -> bool:
    return host in OPS_HOSTS or host == DOMAIN or host.endswith(f".{DOMAIN}")


# a monitor is judged by the host it watches, whatever its name: another project's may be named without a dot;
# only a push monitor, named without a dot, watches the base RetroSpeedLab stands on: a disk, a heartbeat, the backups
def ours(monitor: Monitor) -> bool:
    if monitor.name.startswith(STATUS_PAGE_PREFIX):
        return True
    if host := urlsplit(monitor.url or "").hostname or monitor.hostname:
        return ours_host(host)
    return monitor.type == PUSH and ("." not in monitor.name or ours_host(monitor.name))


class KumaMessage(BaseModel):
    heartbeat: Heartbeat | None = None
    monitor: Monitor | None = None


def kuma_router(token: str, bugsink: BugsinkAlerts) -> APIRouter:
    router = APIRouter(prefix="/kuma", tags=["kuma"])

    @router.post("/webhook", status_code=status.HTTP_204_NO_CONTENT)
    async def receive(message: KumaMessage, token_given: Annotated[str, Query(alias="token")]) -> None:
        if not compare_digest(token_given.encode(), token.encode()):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        if message.heartbeat is None or message.monitor is None or message.heartbeat.status not in {DOWN, UP}:
            logger.info("Uptime Kuma sent a message without a down or up heartbeat")
            return
        if not ours(message.monitor):
            logger.debug(f"Uptime Kuma: {message.monitor.name} is another project's monitor")
            return
        subject = monitor_name(message.monitor.name)
        cause = f"Uptime Kuma reports {subject} down: {message.heartbeat.msg}"
        found = finding("kuma_alert", ALERTS.rules.kuma_alert, subject, cause, 1, "monitor")
        await bugsink.track(found, message.heartbeat.status == DOWN, utc_now())

    return router

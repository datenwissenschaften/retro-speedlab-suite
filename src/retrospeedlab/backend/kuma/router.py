from hmac import compare_digest
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from loguru import logger
from pydantic import BaseModel

from retrospeedlab.uptime import DOWN, monitor_name

from ..alerts.bugsink import BugsinkAlerts
from ..alerts.finding import finding
from ..alerts.rules import ALERTS
from ..database import utc_now

UP = 1


class Heartbeat(BaseModel):
    status: int
    msg: str


class Monitor(BaseModel):
    name: str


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
        subject = monitor_name(message.monitor.name)
        cause = f"Uptime Kuma reports {subject} down: {message.heartbeat.msg}"
        found = finding("kuma_alert", ALERTS.rules.kuma_alert, subject, cause, 1, "monitor")
        await bugsink.track(found, message.heartbeat.status == DOWN, utc_now())

    return router

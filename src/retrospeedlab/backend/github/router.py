import json
from typing import Annotated

import httpx
from fastapi import APIRouter, Header, HTTPException, Request, status
from loguru import logger
from sqlalchemy.orm import Session

from ..alerts.bugsink import BugsinkAlerts
from ..alerts.ci import RED, SUCCESS, CiRun
from ..alerts.rules import ALERTS
from ..config import GITHUB_TOKEN, GITHUB_WEBHOOK_SECRET
from ..database import engine, utc_now
from .fixes import resolve_fixed
from .payload import Payload, repository
from .security import security_alert
from .signature import signed

WORKFLOW_RUN = "workflow_run"
PULL_REQUEST = "pull_request"
MAIN = "main"
MAIN_EVENTS = frozenset({"push", "schedule", "workflow_dispatch"})
JOBS_PAGE = 100
REQUEST_TIMEOUT_SECONDS = 10.0


def main_run(payload: Payload) -> bool:
    run = payload["workflow_run"]
    return (
        payload["action"] == "completed"
        and run["head_branch"] == MAIN
        and run["event"] in MAIN_EVENTS
        and run["conclusion"] in RED | {SUCCESS}
    )


async def failed_jobs(url: str) -> list[str]:
    headers = {"Authorization": f"Bearer {GITHUB_TOKEN}"}
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, headers=headers) as client:
        response = await client.get(url, params={"filter": "latest", "per_page": JOBS_PAGE})
    response.raise_for_status()
    return [job["name"] for job in response.json()["jobs"] if job["conclusion"] in RED]


async def record_ci(payload: Payload) -> None:
    run = payload["workflow_run"]
    jobs = [] if run["conclusion"] == SUCCESS else await failed_jobs(run["jobs_url"])
    with Session(engine) as session:
        session.merge(
            CiRun(
                repository=repository(payload),
                workflow=run["name"],
                conclusion=run["conclusion"],
                failed_jobs=jobs,
                url=run["html_url"],
            )
        )
        session.commit()
    logger.info(f"GitHub: {run['name']} on main of {repository(payload)}: {run['conclusion']}")


def github_router(bugsink: BugsinkAlerts) -> APIRouter:
    router = APIRouter(prefix="/github", tags=["github"])

    @router.post("/webhook", status_code=status.HTTP_204_NO_CONTENT)
    async def receive(
        request: Request,
        x_github_event: Annotated[str, Header()],
        x_hub_signature_256: Annotated[str, Header()],
    ) -> None:
        body = await request.body()
        if not signed(body, x_hub_signature_256, GITHUB_WEBHOOK_SECRET):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")
        payload = json.loads(body)
        if x_github_event == WORKFLOW_RUN and main_run(payload):
            await record_ci(payload)
        security = security_alert(ALERTS.rules.security_alert, x_github_event, payload)
        if security is not None:
            await bugsink.track(security.finding, security.opened, utc_now())
        if x_github_event == PULL_REQUEST:
            await resolve_fixed(bugsink, payload)

    return router

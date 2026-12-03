import asyncio
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool
from loguru import logger
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..database import get_session
from ..upload_key import require_upload_key
from .model import (
    MaintainerClick,
    MaintainerClickResult,
    MaintainerRun,
    MaintainerRunUpload,
    OpsApproval,
    OpsApprovalResult,
    OpsProposal,
    OpsProposalUpload,
    OpsRunApproval,
    OpsRunApprovalResult,
)

router = APIRouter(prefix="/maintainer", tags=["maintainer"])
LONGEST_WAIT_SECONDS = 25
CHECK_SECONDS = 0.5
SessionDependency = Annotated[Session, Depends(get_session)]


@router.put("/runs/{name}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def upsert_run(name: str, upload: MaintainerRunUpload, session: SessionDependency) -> None:
    run = session.scalars(select(MaintainerRun).where(MaintainerRun.name == name)).one_or_none()
    if run is None:
        run = MaintainerRun(name=name)
        session.add(run)
    run.finished_at = upload.finished_at
    run.pull_requests = upload.pull_requests
    run.resolved_issues = upload.resolved_issues
    session.commit()
    logger.info(
        f"Maintainer run {name}: {upload.pull_requests} pull requests, {upload.resolved_issues} issues resolved"
    )


def waiting_clicks(session: Session) -> list[MaintainerClickResult]:
    clicks = session.scalars(select(MaintainerClick).order_by(MaintainerClick.id))
    found = [
        MaintainerClickResult(
            id=click.id,
            surface=click.surface,
            component=click.component,
            application=click.application,
            token=click.token,
            clicked=click.created,
        )
        for click in clicks
    ]
    session.rollback()
    return found


@router.get("/actions", dependencies=[Depends(require_upload_key)])
async def read_actions(
    session: SessionDependency, wait: Annotated[int, Query(ge=0, le=LONGEST_WAIT_SECONDS)]
) -> list[MaintainerClickResult]:
    deadline = time.monotonic() + wait
    while not (clicks := await run_in_threadpool(waiting_clicks, session)) and time.monotonic() < deadline:
        await asyncio.sleep(CHECK_SECONDS)
    return clicks


@router.delete("/actions/{action}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def delete_action(action: int, session: SessionDependency) -> None:
    if session.execute(delete(MaintainerClick).where(MaintainerClick.id == action)).rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No maintainer action {action}")
    session.commit()


@router.get("/ops-approvals/{host}")
def read_ops_approvals(host: str, session: SessionDependency) -> list[OpsApprovalResult]:
    query = select(OpsApproval).where(OpsApproval.host == host, OpsApproval.expiry > int(time.time()))
    return [
        OpsApprovalResult(
            host=approval.host,
            commit=approval.commit,
            digest=approval.digest,
            expiry=approval.expiry,
            nonce=approval.nonce,
            signature=approval.signature,
            table=approval.table,
        )
        for approval in session.scalars(query.order_by(OpsApproval.id))
    ]


@router.post("/ops-proposals", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def create_ops_proposal(upload: OpsProposalUpload, session: SessionDependency) -> None:
    if session.scalars(select(OpsProposal).where(OpsProposal.proposal == upload.id)).one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Proposal {upload.id} exists")
    session.add(OpsProposal(proposal=upload.id, host=upload.host, words=" ".join(upload.words)))
    session.commit()
    logger.info(f"Maintainer: proposed `{' '.join(upload.words)}` on {upload.host} as {upload.id}")


@router.get("/ops-proposals/{proposal}/approval", dependencies=[Depends(require_upload_key)])
def read_ops_run_approval(proposal: str, session: SessionDependency) -> OpsRunApprovalResult:
    approval = session.scalars(select(OpsRunApproval).where(OpsRunApproval.proposal == proposal)).one_or_none()
    if approval is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Proposal {proposal} is not approved")
    return OpsRunApprovalResult(expiry=approval.expiry, nonce=approval.nonce, signature=approval.signature)

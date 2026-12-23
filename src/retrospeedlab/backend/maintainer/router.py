import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_session
from ..upload_key import require_upload_key
from .model import MaintainerRun, MaintainerRunUpload, OpsApproval, OpsApprovalResult
from .ops import SIGNING, ReachChanged, Widening, ask_owner, closed_asks, discarded, signed_table

router = APIRouter(prefix="/maintainer", tags=["maintainer"])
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


# the steward asks after a merge; the backend signs only a table that widens nothing and asks the owner for the rest
@router.post("/ops-tables/{commit}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def sign_ops_table(commit: str, session: SessionDependency) -> None:
    with SIGNING:
        try:
            signed = signed_table(session, commit, int(time.time()), by_owner=False)
            # a commit signed before signs nothing new, so the ask for another one stays open
            closed = closed_asks(session) if signed else []
            session.commit()
            discarded(closed)
        # a table without a field the gate needs is a KeyError, refused like any other unsigned table
        except (ValueError, KeyError) as error:
            if isinstance(error, Widening):
                ask_owner(session, error)
            logger.warning(f"Maintainer: the ops table of {commit} is not signed: {error!r}")
            code = status.HTTP_503_SERVICE_UNAVAILABLE if isinstance(error, ReachChanged) else status.HTTP_409_CONFLICT
            raise HTTPException(status_code=code, detail=str(error)) from error
    logger.info(
        f"Maintainer: signed the ops table of {commit} for {', '.join(kept.host for kept in signed) or 'nobody new'}"
    )

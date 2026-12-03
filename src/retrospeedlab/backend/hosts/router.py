from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..alerts.rules import ALERTS
from ..database import get_session
from ..lakehouse.outbox import HOST_METRICS, publish
from ..upload_key import require_upload_key
from .model import HostMetrics, host_report, lake_payload

router = APIRouter(prefix="/hosts", tags=["hosts"])


@router.put("/{host}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def report_host(host: str, metrics: HostMetrics, session: Annotated[Session, Depends(get_session)]) -> None:
    if host not in ALERTS.hosts:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No host is called {host}")
    session.merge(host_report(host, metrics))
    publish(session, HOST_METRICS, host, lake_payload(host, metrics))
    session.commit()

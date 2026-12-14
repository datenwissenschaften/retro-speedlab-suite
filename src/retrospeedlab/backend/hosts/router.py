from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..alerts.rules import ALERTS
from ..database import get_session, utc_now
from ..lakehouse.outbox import HOST_METRICS, publish
from ..sso.gate import Gate
from ..upload_key import require_upload_key
from .inventory import SERVERS, AppsReport, HostApps, Server, server
from .model import HostMetrics, host_report, lake_payload

router = APIRouter(prefix="/hosts", tags=["hosts"])
SessionDependency = Annotated[Session, Depends(get_session)]


@router.put("/{host}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def report_host(host: str, metrics: HostMetrics, session: SessionDependency) -> None:
    if host not in ALERTS.hosts:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No host is called {host}")
    session.merge(host_report(host, metrics))
    publish(session, HOST_METRICS, host, lake_payload(host, metrics))
    session.commit()


@router.put("/{host}/apps", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def report_apps(host: str, report: AppsReport, session: SessionDependency) -> None:
    if host not in SERVERS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No server is called {host}")
    apps = [app.model_dump() for app in report.apps]
    session.merge(HostApps(host=host, received_at=utc_now(), apps=apps))
    session.commit()


def admin_router(gate: Gate) -> APIRouter:
    admin = APIRouter(prefix="/admin", tags=["admin"], include_in_schema=False)

    def owner(request: Request) -> None:
        if gate.session_age(request) is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in as the owner")

    @admin.get("/inventory", dependencies=[Depends(owner)])
    def inventory(session: SessionDependency) -> list[Server]:
        now = utc_now()
        return [server(host, session.get(HostApps, host), now) for host in SERVERS]

    return admin

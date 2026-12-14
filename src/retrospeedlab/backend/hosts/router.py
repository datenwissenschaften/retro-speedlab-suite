from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..database import get_session, utc_now
from ..lakehouse.outbox import HOST_METRICS, publish
from ..sso.gate import Gate
from ..upload_key import require_upload_key
from .external import External, Signals, external_services
from .inventory import SERVERS, AppsReport, HostApps, Server, server
from .model import Frozen, HostMetrics, HostReport, host_report, lake_payload
from .system import HostSystem, SystemReport
from .uptime import HostUptime, Uptime, UptimeReport, latest, reported, uptime

router = APIRouter(prefix="/hosts", tags=["hosts"])
SessionDependency = Annotated[Session, Depends(get_session)]


class Inventory(Frozen):
    servers: list[Server]
    uptime: Uptime | None
    external: list[External]


def known_server(host: str) -> None:
    if host not in SERVERS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No server is called {host}")


@router.put("/{host}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def report_host(host: str, metrics: HostMetrics, session: SessionDependency) -> None:
    known_server(host)
    session.merge(host_report(host, metrics))
    publish(session, HOST_METRICS, host, lake_payload(host, metrics))
    session.commit()


@router.put("/{host}/apps", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def report_apps(host: str, report: AppsReport, session: SessionDependency) -> None:
    known_server(host)
    apps = [app.model_dump() for app in report.apps]
    session.merge(HostApps(host=host, received_at=utc_now(), apps=apps))
    session.commit()


@router.put("/{host}/system", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def report_system(host: str, report: SystemReport, session: SessionDependency) -> None:
    known_server(host)
    session.merge(HostSystem(host=host, received_at=utc_now(), report=report.model_dump(mode="json")))
    session.commit()


@router.put("/{host}/uptime", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def report_uptime(host: str, report: UptimeReport, session: SessionDependency) -> None:
    known_server(host)
    monitors = [monitor.model_dump() for monitor in report.monitors]
    session.merge(HostUptime(host=host, received_at=utc_now(), monitors=monitors))
    session.commit()


def admin_router(gate: Gate, signals: Signals) -> APIRouter:
    admin = APIRouter(prefix="/admin", tags=["admin"], include_in_schema=False)

    def owner(request: Request) -> None:
        if gate.session_age(request) is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in as the owner")

    @admin.get("/inventory", dependencies=[Depends(owner)])
    def inventory(session: SessionDependency) -> Inventory:
        now = utc_now()
        kuma = latest(session)
        monitors = reported(kuma)
        servers = [
            server(
                host,
                session.get(HostReport, host),
                session.get(HostApps, host),
                session.get(HostSystem, host),
                monitors,
                now,
            )
            for host in SERVERS
        ]
        others = [monitor for monitor in monitors if not any(monitor in shown.monitors for shown in servers)]
        return Inventory(
            servers=servers, uptime=uptime(kuma, others, now), external=external_services(signals, session, now)
        )

    return admin

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from ..database import get_session, utc_now
from ..upload_key import require_upload_key
from .airflow import TaskReport, record_task
from .crash_loops import CrashLoopReport, crash_loops

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.post("/airflow", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def report_airflow_task(report: TaskReport, session: Annotated[Session, Depends(get_session)]) -> None:
    record_task(session, report)


@router.post("/search-crash-loop", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def report_search_crash_loop(report: CrashLoopReport) -> None:
    crash_loops.report(report, utc_now())

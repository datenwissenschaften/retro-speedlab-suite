import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import OPENROUTER
from ..database import get_session
from ..lakehouse.outbox import LAB_REPORTS, publish
from ..lakehouse.payloads import report_key, report_payload
from ..live.router import live_game
from ..narration.line import Refusal
from ..upload_key import require_upload_key
from .card import write_card
from .model import Report, ReportResponse, ReportSource, game_reports

router = APIRouter(prefix="/reports", tags=["reports"])
SessionDependency = Annotated[Session, Depends(get_session)]


@router.get("", response_model=list[ReportResponse])
def read_reports(session: SessionDependency) -> list[Report]:
    return game_reports(session, live_game())


def kept_report(session: Session, game: str, name: str, headline: str, lines: list[str]) -> ReportResponse:
    report = session.scalars(select(Report).where(Report.game == game, Report.name == name)).one_or_none()
    if report is None:
        report = Report(game=game, name=name)
        session.add(report)
    report.headline = headline
    report.lines = lines
    session.flush()
    publish(session, LAB_REPORTS, report_key(report), report_payload(report))
    session.commit()
    return ReportResponse.model_validate(report)


@router.put("/{game}/{name}", response_model=ReportResponse, dependencies=[Depends(require_upload_key)])
async def upsert_report(game: str, name: str, source: ReportSource, session: SessionDependency) -> ReportResponse:
    if OPENROUTER is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Report cards need OpenRouter")
    try:
        headline, lines = await write_card(OPENROUTER, source.title, source.text)
    except Refusal as refusal:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(refusal)) from refusal
    report = await asyncio.to_thread(kept_report, session, game, name, headline, lines)
    logger.info(f"Lab report {name} of {game}: {headline}")
    return report

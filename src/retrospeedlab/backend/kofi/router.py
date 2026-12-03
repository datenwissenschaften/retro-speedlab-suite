import asyncio
from hmac import compare_digest
from typing import Annotated
from urllib.parse import parse_qs

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from loguru import logger
from pydantic import ValidationError
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_session
from ..discord.settings import DiscordSettings
from ..lakehouse.outbox import DONATIONS, publish
from ..lakehouse.payloads import donation_payload
from ..request_body import capped_body
from .payment import Donation, Payment, donation
from .thanks import Thanks, celebrate, thanks

MAX_BYTES = 64 * 1024
DATA = "data"
THANKS_READ = 30
THANKS_SHOWN = 10

SessionDependency = Annotated[Session, Depends(get_session)]
thanks_router = APIRouter(prefix="/kofi", tags=["kofi"])


@thanks_router.get("/thanks")
def read_thanks(session: SessionDependency) -> list[Thanks]:
    recent = session.scalars(select(Donation).order_by(Donation.created.desc()).limit(THANKS_READ))
    return [said for said in map(thanks, recent) if said is not None][:THANKS_SHOWN]


def payment(body: bytes) -> Payment:
    form = parse_qs(body.decode())
    if DATA not in form:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Ko-fi sends a data field")
    try:
        return Payment.model_validate_json(form[DATA][0])
    except ValidationError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)) from error


def recorded(session: Session, stored: Donation) -> bool:
    seen = or_(Donation.message_id == stored.message_id, Donation.transaction_id == stored.transaction_id)
    if session.scalars(select(Donation).where(seen)).first() is not None:
        return False
    payload = donation_payload(stored)
    session.add(stored)
    publish(session, DONATIONS, payload["message_id"], payload)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return False
    return True


def kofi_router(token: str, discord: DiscordSettings | None) -> APIRouter:
    router = APIRouter(prefix="/kofi", tags=["kofi"])

    @router.post("/webhook")
    async def receive(request: Request, background: BackgroundTasks, session: SessionDependency) -> None:
        paid = payment(await capped_body(request, MAX_BYTES))
        if not compare_digest(paid.verification_token.encode(), token.encode()):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid verification token")
        if paid.test:
            logger.info(f"Ko-fi sent a test {paid.type}, which shows nowhere")
            return
        said = thanks(donation(paid))
        if not await asyncio.to_thread(recorded, session, donation(paid)):
            logger.info(f"Ko-fi sent {paid.message_id} again")
            return
        if said is not None:
            background.add_task(celebrate, said, discord)

    return router

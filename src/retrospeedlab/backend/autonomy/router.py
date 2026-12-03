from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_session
from ..upload_key import require_upload_key
from .switch import paused

router = APIRouter(prefix="/autonomy", tags=["autonomy"], dependencies=[Depends(require_upload_key)])


class SwitchState(BaseModel):
    paused: bool


@router.get("/switch")
def read_switch(session: Annotated[Session, Depends(get_session)]) -> SwitchState:
    return SwitchState(paused=paused(session))

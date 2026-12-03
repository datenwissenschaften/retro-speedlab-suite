from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_session
from ..lakehouse.lake import SOURCE_NUMBERS, rows
from ..lakehouse.platform import SourceNumber
from .lab import read_lab_analytics
from .maintainer import read_maintainer_analytics
from .model import TechStack
from .traffic import traffic

SUITE = "retro-speedlab-suite"

router = APIRouter(prefix="/tech-stack", tags=["tech-stack"])


@router.get("", response_model=TechStack)
def read_tech_stack(session: Annotated[Session, Depends(get_session)]) -> TechStack:
    return TechStack(
        module=SUITE,
        numbers=[SourceNumber(**row) for row in rows(SOURCE_NUMBERS)],
        backend=traffic.analytics(),
        lab=read_lab_analytics(session),
        maintainer=read_maintainer_analytics(session),
    )

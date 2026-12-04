from hmac import compare_digest
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..database import get_session, utc_now
from ..engagement.shipped import shipped
from .ab_tests import AbTests, ab_tests
from .daily import DAY, DailyNumbers, daily_numbers
from .lake import DAILY_NUMBERS, ENGAGEMENT_EXPERIMENTS, rows

bearer = HTTPBearer()
Credentials = Annotated[HTTPAuthorizationCredentials, Depends(bearer)]
SessionDependency = Annotated[Session, Depends(get_session)]


# the owner's console sends the same CONSOLE_API_KEY as a bearer token that the backend sends to the console
def console_router(key: str) -> APIRouter:
    def owner(credentials: Credentials) -> None:
        if not compare_digest(credentials.credentials.encode(), key.encode()):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    router = APIRouter(prefix="/lakehouse", tags=["lakehouse"], dependencies=[Depends(owner)])

    @router.get("/daily-numbers")
    def read_daily_numbers() -> DailyNumbers:
        return daily_numbers(rows(DAILY_NUMBERS), utc_now().date() - DAY)

    @router.get("/ab-tests")
    def read_ab_tests(session: SessionDependency) -> AbTests:
        return ab_tests(rows(ENGAGEMENT_EXPERIMENTS), shipped(session))

    return router

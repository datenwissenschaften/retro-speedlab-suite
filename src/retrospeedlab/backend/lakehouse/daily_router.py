from hmac import compare_digest
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..database import utc_now
from .daily import DAY, DailyNumbers, daily_numbers
from .lake import DAILY_NUMBERS, rows

bearer = HTTPBearer()
Credentials = Annotated[HTTPAuthorizationCredentials, Depends(bearer)]


# the owner's console sends the same CONSOLE_API_KEY as a bearer token that the backend sends to the console
def daily_numbers_router(key: str) -> APIRouter:
    router = APIRouter(prefix="/lakehouse", tags=["lakehouse"])

    @router.get("/daily-numbers")
    def read_daily_numbers(credentials: Credentials) -> DailyNumbers:
        if not compare_digest(credentials.credentials.encode(), key.encode()):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
        return daily_numbers(rows(DAILY_NUMBERS), utc_now().date() - DAY)

    return router

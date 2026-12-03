import asyncio
import json
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..ask.command import APPLICATION_COMMAND, DEFERRED_REPLY, answer_later, is_ask
from ..autonomy.switch import is_switch_click, switched
from ..database import get_session
from ..maintainer.clicks import is_maintainer_click, recorded_click
from .review import COMPONENT, PING, PONG, InvalidSignature, verify
from .settings import PromotionSettings

SessionDependency = Annotated[Session, Depends(get_session)]


def interactions_router(settings: PromotionSettings, ask_key: str | None) -> APIRouter:
    router = APIRouter(prefix="/promotion", tags=["promotion"], include_in_schema=False)

    @router.post("/interactions")
    async def interact(
        request: Request,
        session: SessionDependency,
        background: BackgroundTasks,
        x_signature_ed25519: Annotated[str, Header()],
        x_signature_timestamp: Annotated[str, Header()],
    ) -> dict[str, object]:
        body = await request.body()
        try:
            verify(settings.public_key, x_signature_ed25519, x_signature_timestamp, body)
        except InvalidSignature as error:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(error)) from error
        interaction = json.loads(body)
        if interaction["type"] == PING:
            return {"type": PONG}
        if interaction["type"] == APPLICATION_COMMAND:
            if ask_key is None or not is_ask(interaction):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown command")
            background.add_task(answer_later, ask_key, interaction)
            return {"type": DEFERRED_REPLY}
        if interaction["type"] != COMPONENT:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only buttons and /ask are handled")
        if is_switch_click(interaction):
            return await asyncio.to_thread(switched, session, interaction, settings.approver)
        if is_maintainer_click(interaction):
            return await asyncio.to_thread(recorded_click, session, interaction, settings.approver)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown button")

    return router

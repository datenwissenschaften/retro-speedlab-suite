from fastapi import APIRouter

from .herald import ReleaseHerald
from .model import Release


def releases_router(herald: ReleaseHerald) -> APIRouter:
    router = APIRouter(prefix="/games", tags=["games"])

    @router.get("/releases")
    def read_releases() -> list[Release]:
        return herald.recent

    return router

from secrets import token_urlsafe
from typing import Annotated
from urllib.parse import urlencode

from cachetools import TTLCache
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import API_URL

from ..database import get_session, utc_now
from ..sso.gate import Gate
from ..upload_key import require_upload_key
from . import devto, linkedin
from .model import (
    DRAFT,
    PUBLISHED,
    REPLACEABLE,
    Article,
    ArticleState,
    ArticleUpload,
    LinkedInGrant,
    LinkedInState,
    Slug,
)
from .settings import ArticleKeys

STATE_BYTES = 32
STATE_SECONDS = 600
PENDING_STATES = 4
CONNECT_PATH = "/articles/linkedin/connect"
SessionDependency = Annotated[Session, Depends(get_session)]
UploadKey = [Depends(require_upload_key)]


def state_of(article: Article) -> ArticleState:
    return ArticleState(
        slug=article.slug,
        title=article.title,
        status=article.status,
        error=article.error,
        blog_url=article.blog_url,
        linkedin_url=article.linkedin_url,
        devto_url=article.devto_url,
        published=article.published,
        payloads=article.payloads,
    )


def articles_router(gate: Gate | None, keys: ArticleKeys | None, sso_url: str | None) -> APIRouter:
    router = APIRouter(prefix="/articles", tags=["articles"], include_in_schema=False)
    states: TTLCache[str, bool] = TTLCache(maxsize=PENDING_STATES, ttl=STATE_SECONDS)

    def owner(request: Request) -> None:
        if gate is None or keys is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="LinkedIn is not set up")
        if gate.session_age(request) is None:
            target = urlencode({"rd": f"{API_URL}{CONNECT_PATH}"})
            raise HTTPException(status_code=status.HTTP_303_SEE_OTHER, headers={"Location": f"{sso_url}/?{target}"})

    @router.put("/{slug}", status_code=status.HTTP_204_NO_CONTENT, dependencies=UploadKey)
    def upload(slug: Slug, draft: ArticleUpload, session: SessionDependency) -> None:
        if missing := draft.missing_images(slug):
            raise HTTPException(status_code=422, detail=f"Images without a file under /blog/{slug}/: {missing}")
        article = session.get(Article, slug)
        if article is not None and article.status not in REPLACEABLE:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"{slug} is {article.status}")
        if article is None:
            article = Article(slug=slug)
            session.add(article)
        for field, value in draft.model_dump().items():
            setattr(article, field, value)
        article.status, article.payloads, article.error = DRAFT, None, None
        session.commit()
        logger.info(f"Articles: draft {slug} arrived")

    @router.get("/linkedin", dependencies=UploadKey)
    def linkedin_state(session: SessionDependency) -> LinkedInState:
        grant = session.scalars(select(LinkedInGrant).order_by(LinkedInGrant.id.desc())).first()
        return LinkedInState(connected=grant is not None, expires=None if grant is None else grant.expires)

    @router.get("/linkedin/connect", dependencies=[Depends(owner)])
    def connect() -> RedirectResponse:
        state = token_urlsafe(STATE_BYTES)
        states[state] = True
        return RedirectResponse(linkedin.authorize_url(keys, state), status_code=status.HTTP_303_SEE_OTHER)

    @router.get("/linkedin/callback", dependencies=[Depends(owner)])
    async def callback(code: str, state: str, session: SessionDependency) -> HTMLResponse:
        if state not in states:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Start at {CONNECT_PATH}")
        del states[state]
        token, person, expires = await linkedin.granted(keys, code, utc_now())
        session.add(LinkedInGrant(access_token=token, person=person, expires=expires))
        session.commit()
        logger.info(f"Articles: LinkedIn is connected until {expires:%Y-%m-%d}")
        return HTMLResponse(f"<p>LinkedIn is connected until {expires:%d %B %Y}. You can close this tab.</p>")

    # each published article's dev.to views, which the drafting job's title learner reads
    @router.get("/views", dependencies=UploadKey)
    async def views(session: SessionDependency) -> dict[str, int]:
        query = select(Article).where(Article.status == PUBLISHED, Article.devto_id.is_not(None))
        posted = {article.devto_id: article.slug for article in session.scalars(query)}
        if keys is None or not posted:
            return {}
        reach = await devto.reach(keys.devto_key)
        return {slug: reach[devto_id].views for devto_id, slug in posted.items() if devto_id in reach}

    @router.get("/{slug}", dependencies=UploadKey)
    def read(slug: Slug, session: SessionDependency) -> ArticleState:
        article = session.get(Article, slug)
        if article is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No article {slug}")
        return state_of(article)

    @router.get("", dependencies=UploadKey)
    def listed(session: SessionDependency) -> list[ArticleState]:
        return [state_of(article) for article in session.scalars(select(Article).order_by(Article.created))]

    return router

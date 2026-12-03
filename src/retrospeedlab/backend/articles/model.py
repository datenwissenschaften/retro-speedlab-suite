import re
from base64 import b64decode
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints, model_validator
from sqlalchemy import JSON, Boolean, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, utc_now
from .settings import BLOG_PATH, COVER

DRAFT = "draft"
APPROVED = "approved"
RENDERED = "rendered"
PUBLISHED = "published"
FAILED = "failed"
DISMISSED = "dismissed"
REPLACEABLE = (DRAFT, DISMISSED)
LONGEST_LINKEDIN = 2800
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)")
OWN_HEADING = re.compile(r"^# ", re.MULTILINE)
CODE_BLOCK = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)

Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=64)]
FileName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]+\.(?:jpg|png|svg)$")]
Tag = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]{1,30}$")]


class Article(Base):
    __tablename__ = "articles"

    slug: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(String(200))
    tags: Mapped[list[str]] = mapped_column(JSON)
    cover_alt: Mapped[str] = mapped_column(String(200))
    markdown: Mapped[str] = mapped_column(Text)
    linkedin: Mapped[str] = mapped_column(Text)
    files: Mapped[dict[str, str]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), default=DRAFT)
    error: Mapped[str | None] = mapped_column(Text, default=None)
    approved: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    blog_url: Mapped[str | None] = mapped_column(String(300), default=None)
    live: Mapped[bool] = mapped_column(Boolean, default=False)
    linkedin_url: Mapped[str | None] = mapped_column(String(300), default=None)
    devto_url: Mapped[str | None] = mapped_column(String(300), default=None)
    devto_id: Mapped[int | None] = mapped_column(default=None)
    published: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    payloads: Mapped[dict[str, Any] | None] = mapped_column(JSON, default=None)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class LinkedInGrant(Base):
    __tablename__ = "linkedin_grants"

    id: Mapped[int] = mapped_column(primary_key=True)
    access_token: Mapped[str] = mapped_column(Text)
    person: Mapped[str] = mapped_column(String(100))
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ArticleUpload(BaseModel):
    title: Annotated[str, StringConstraints(min_length=10, max_length=128)]
    description: Annotated[str, StringConstraints(min_length=50, max_length=200)]
    tags: Annotated[list[Tag], Field(min_length=1, max_length=4)]
    cover_alt: Annotated[str, StringConstraints(min_length=10, max_length=200)]
    markdown: Annotated[str, StringConstraints(min_length=500)]
    linkedin: Annotated[str, StringConstraints(min_length=100, max_length=LONGEST_LINKEDIN)]
    files: dict[FileName, str]

    @model_validator(mode="after")
    def complete(self) -> "ArticleUpload":
        if COVER not in self.files:
            raise ValueError(f"An article needs its {COVER}")
        if OWN_HEADING.search(CODE_BLOCK.sub("", self.markdown)):
            raise ValueError("The title is the page's only H1, so the Markdown starts its headings at ##")
        for data in self.files.values():
            b64decode(data, validate=True)
        return self

    def missing_images(self, slug: str) -> list[str]:
        prefix = f"{BLOG_PATH}/{slug}/"
        shown = IMAGE.findall(self.markdown)
        return [image for image in shown if not image.startswith(prefix) or image[len(prefix) :] not in self.files]


class LinkedInState(BaseModel):
    connected: bool
    expires: datetime | None


class ArticleState(BaseModel):
    slug: str
    title: str
    status: str
    error: str | None
    blog_url: str | None
    linkedin_url: str | None
    devto_url: str | None
    published: datetime | None
    payloads: dict[str, Any] | None

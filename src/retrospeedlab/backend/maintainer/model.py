from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class MaintainerRun(Base):
    __tablename__ = "maintainer_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True)
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    pull_requests: Mapped[int]
    resolved_issues: Mapped[int]


class MaintainerRunUpload(BaseModel):
    finished_at: datetime
    pull_requests: int
    resolved_issues: int


class MaintainerClick(Base):
    __tablename__ = "maintainer_clicks"

    id: Mapped[int] = mapped_column(primary_key=True)
    surface: Mapped[str] = mapped_column(String(100))
    component: Mapped[str] = mapped_column(String(100))
    application: Mapped[str] = mapped_column(String(32))
    token: Mapped[str] = mapped_column(Text)


class OpsApproval(Base):
    __tablename__ = "ops_approvals"

    id: Mapped[int] = mapped_column(primary_key=True)
    host: Mapped[str] = mapped_column(String(40))
    commit: Mapped[str] = mapped_column(String(40))
    digest: Mapped[str] = mapped_column(String(64))
    expiry: Mapped[int]
    nonce: Mapped[str] = mapped_column(String(32), unique=True)
    signature: Mapped[str] = mapped_column(String(128))
    table: Mapped[str] = mapped_column(Text)


class OpsProposal(Base):
    __tablename__ = "ops_proposals"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal: Mapped[str] = mapped_column(String(8), unique=True)
    host: Mapped[str] = mapped_column(String(40))
    words: Mapped[str] = mapped_column(String(512))


class OpsRunApproval(Base):
    __tablename__ = "ops_run_approvals"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal: Mapped[str] = mapped_column(String(8), unique=True)
    expiry: Mapped[int]
    nonce: Mapped[str] = mapped_column(String(32))
    signature: Mapped[str] = mapped_column(String(128))


class OpsDenial(Base):
    __tablename__ = "ops_denials"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal: Mapped[str] = mapped_column(String(8), unique=True)


Word = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9._:=@-]{1,40}$")]


class OpsProposalUpload(BaseModel):
    id: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{8}$")]
    host: Annotated[str, StringConstraints(pattern=r"^[a-z-]{1,40}$")]
    words: Annotated[list[Word], Field(min_length=1, max_length=12)]


class OpsRunApprovalResult(BaseModel):
    expiry: int
    nonce: str
    signature: str


class OpsApprovalResult(BaseModel):
    host: str
    commit: str
    digest: str
    expiry: int
    nonce: str
    signature: str
    table: str


class MaintainerClickResult(BaseModel):
    id: int
    surface: str
    component: str
    application: str
    token: str
    clicked: datetime

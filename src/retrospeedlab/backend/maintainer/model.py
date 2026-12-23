from datetime import datetime

from pydantic import BaseModel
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


class OpsApprovalResult(BaseModel):
    host: str
    commit: str
    digest: str
    expiry: int
    nonce: str
    signature: str
    table: str


# the owner's open ask to sign a wider table: its Discord message, closed once a table is signed or a newer ask posts;
# while it is open the same table against the same last signed one is not asked again
class OpsAsk(Base):
    __tablename__ = "ops_asks"

    message: Mapped[str] = mapped_column(String(20), primary_key=True)
    commit: Mapped[str] = mapped_column(String(40))
    asked: Mapped[str] = mapped_column(String(64))

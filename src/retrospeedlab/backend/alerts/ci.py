from sqlalchemy import JSON, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base
from .readings import CiFailure

SUCCESS = "success"
RED = frozenset({"failure", "timed_out", "startup_failure"})


class CiRun(Base):
    __tablename__ = "main_ci_runs"

    repository: Mapped[str] = mapped_column(String(100), primary_key=True)
    workflow: Mapped[str] = mapped_column(String(200), primary_key=True)
    conclusion: Mapped[str] = mapped_column(String(32))
    failed_jobs: Mapped[list[str]] = mapped_column(JSON)
    url: Mapped[str] = mapped_column(String(500))


def ci_failures(session: Session) -> list[CiFailure]:
    failed = session.scalars(select(CiRun).where(CiRun.conclusion != SUCCESS))
    return [CiFailure(run.repository, run.workflow, run.failed_jobs, run.url) for run in failed]

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, PositiveInt
from sqlalchemy import DateTime, String, Text, delete, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base, utc_now
from .readings import TaskFailure

FAILED = "failed"


class AirflowTaskState(Base):
    __tablename__ = "airflow_task_states"

    dag: Mapped[str] = mapped_column(String(100), primary_key=True)
    task: Mapped[str] = mapped_column(String(100), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(250))
    state: Mapped[str] = mapped_column(String(16))
    tries: Mapped[int]
    error: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TaskReport(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    dag: str
    task: str
    run_id: str
    state: Literal["success", "failed"]
    tries: PositiveInt
    error: str | None
    dag_tasks: list[str]


def record_task(session: Session, report: TaskReport) -> None:
    gone = (AirflowTaskState.dag == report.dag) & AirflowTaskState.task.not_in(report.dag_tasks)
    session.execute(delete(AirflowTaskState).where(gone))
    session.merge(AirflowTaskState(**report.model_dump(exclude={"dag_tasks"}), updated_at=utc_now()))
    session.commit()


def failed_tasks(session: Session, job_errors: dict[tuple[str, str, str], str]) -> list[TaskFailure]:
    failed = session.scalars(select(AirflowTaskState).where(AirflowTaskState.state == FAILED))
    return [TaskFailure(state.dag, state.task, state.tries, job_error(state, job_errors)) for state in failed]


def job_error(state: AirflowTaskState, job_errors: dict[tuple[str, str, str], str]) -> str:
    key = (state.dag, state.run_id, state.task)
    if key in job_errors:
        return job_errors[key]
    return state.error if state.error is not None else "no error message"

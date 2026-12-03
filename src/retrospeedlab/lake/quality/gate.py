from datetime import UTC, datetime

from loguru import logger
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import IntegerType, LongType, StringType, StructField, StructType, TimestampType
from spark_data_quality import CheckStatus, SuiteReport

from retrospeedlab.lake.lake.catalog import (
    QUALITY_FAILURES,
    QUALITY_REPORTS,
    STREAM_QUALITY_FAILURES,
    STREAM_QUALITY_REPORTS,
    Table,
)
from retrospeedlab.lake.lake.tables import append_rows, ensure
from retrospeedlab.lake.quality.suites import suite_of
from retrospeedlab.lake.settings import LakeSettings

REPORT = StructType(
    [
        StructField("table", StringType(), False),
        StructField("run", StringType(), False),
        StructField("status", StringType(), False),
        StructField("checks", IntegerType(), False),
        StructField("failed", IntegerType(), False),
        StructField("rows", LongType(), True),
        StructField("checked_at", TimestampType(), False),
        StructField("report", StringType(), False),
    ]
)


STATUS = REPORT.fieldNames().index("status")


class QualityFailure(RuntimeError):
    pass


def report_row(name: str, run: str, report: SuiteReport, checked_at: datetime) -> tuple[object, ...]:
    return (
        name,
        run,
        str(report.status),
        len(report.results),
        sum(result.status is not CheckStatus.PASS for result in report.results),
        rows_of(report),
        checked_at,
        report.model_dump_json(),
    )


def rows_of(report: SuiteReport) -> int | None:
    counted = [result.total_rows for result in report.results if result.total_rows is not None]
    return counted[0] if counted else None


def ensure_stream_failures(spark: SparkSession, lake: LakeSettings) -> None:
    ensure(STREAM_QUALITY_FAILURES, lake, spark.createDataFrame([], REPORT))


# each Delta table has one writer: the batch jobs and the stream keep their reports in their own tables
class Gate:
    def __init__(self, run: str, reports_table: Table, failures_table: Table) -> None:
        self.run = run
        self.reports_table = reports_table
        self.failures_table = failures_table
        self.reports: list[tuple[str, SuiteReport, datetime]] = []

    def check(self, table: Table, rows: DataFrame) -> None:
        suite = suite_of(table)
        if suite is None:
            return
        report = suite.validate(rows)
        self.reports.append((table.full_name, report, datetime.now(UTC)))
        if report.status is not CheckStatus.PASS:
            failed = [result.description for result in report.results if result.status is not CheckStatus.PASS]
            raise QualityFailure(f"{table.full_name} failed its quality gate: {'; '.join(failed)}")

    def flush(self, spark: SparkSession, lake: LakeSettings) -> None:
        if not self.reports:
            return
        rows = [report_row(name, self.run, report, checked_at) for name, report, checked_at in self.reports]
        append_rows(self.reports_table, lake, spark.createDataFrame(rows, REPORT).coalesce(1))
        failures = [row for row in rows if row[STATUS] != CheckStatus.PASS]
        if failures:
            append_rows(self.failures_table, lake, spark.createDataFrame(failures, REPORT))
        logger.info(f"Kept {len(rows)} quality reports of {self.run}")
        self.reports = []


def batch_gate(run: str) -> Gate:
    return Gate(run, QUALITY_REPORTS, QUALITY_FAILURES)


def stream_gate(run: str) -> Gate:
    return Gate(run, STREAM_QUALITY_REPORTS, STREAM_QUALITY_FAILURES)

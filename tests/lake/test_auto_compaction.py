from dataclasses import dataclass
from pathlib import Path

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.lake.batch.maintenance import SMALL_FILE_BYTES

scenarios("features/auto_compaction.feature")

# random 64-character digests barely compress, so this many rows make one file past the small-file size
FULL_SIZE_ROWS = 150_000
DIGEST_BITS = 256
NEW_IDS = 1_000_000


@dataclass(frozen=True, slots=True)
class FullSizeTable:
    path: str
    file: str


def digests(ids: DataFrame) -> DataFrame:
    return ids.select(F.col("id").alias("event_id"), F.sha2(F.col("id").cast("string"), DIGEST_BITS).alias("payload"))


def files(spark: SparkSession, path: str) -> list[str]:
    table = DeltaTable.forPath(spark, path).toDF()
    return [row["file"] for row in table.select(F.input_file_name().alias("file")).distinct().collect()]


@given("a table with one file past the small-file size", target_fixture="table")
def full_size_table(spark: SparkSession, tmp_path: Path) -> FullSizeTable:
    path = str(tmp_path / "table")
    digests(spark.range(FULL_SIZE_ROWS)).coalesce(1).write.format("delta").save(path)
    [file] = files(spark, path)
    assert Path(file.removeprefix("file:")).stat().st_size > SMALL_FILE_BYTES
    return FullSizeTable(path, file)


@when(parsers.parse("the stream merges {count:d} new rows into it {times:d} times"))
def merged(spark: SparkSession, table: FullSizeTable, count: int, times: int) -> None:
    for batch in range(times):
        start = NEW_IDS + batch * count
        rows = digests(spark.range(start, start + count)).repartition(count)
        target = DeltaTable.forPath(spark, table.path).alias("target")
        merge = target.merge(rows.alias("source"), "source.event_id = target.event_id")
        merge.whenMatchedUpdateAll(condition="source.event_id > target.event_id").whenNotMatchedInsertAll().execute()


@then("the full-size file is still in the table")
def full_size_kept(spark: SparkSession, table: FullSizeTable) -> None:
    assert table.file in files(spark, table.path)


@then(parsers.parse("the table holds its first rows and the {merged_rows:d} merged rows"))
def every_row(spark: SparkSession, table: FullSizeTable, merged_rows: int) -> None:
    assert DeltaTable.forPath(spark, table.path).toDF().count() == FULL_SIZE_ROWS + merged_rows

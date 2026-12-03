from datetime import datetime

import httpx
from loguru import logger
from pyspark.sql import SparkSession

from retrospeedlab.lake.quality.gate import Gate
from retrospeedlab.lake.settings import LakeSettings
from retrospeedlab.lake.sources.bronze import ingest
from retrospeedlab.lake.sources.gold import build_source_gold
from retrospeedlab.lake.sources.record import Source
from retrospeedlab.lake.sources.silver import build_source_silver
from retrospeedlab.lake.sources.status import build_sources_status


class SourcesFailed(RuntimeError):
    pass


def reason(error: Exception) -> str:
    if isinstance(error, httpx.HTTPStatusError):
        return f"HTTP {error.response.status_code}"
    return type(error).__name__


def ingest_sources(
    spark: SparkSession, lake: LakeSettings, gate: Gate, sources: list[Source], configured: list[Source], now: datetime
) -> int:
    loaded = 0
    failed: list[str] = []
    for source in sources:
        try:
            loaded += ingest(spark, lake, gate, source)
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as error:
            logger.error(f"{source.name} could not be loaded: {error!r}")
            failed.append(f"{source.name}.{source.stream} ({reason(error)})")
    built = build_source_silver(spark, lake, gate) + build_source_gold(spark, lake, gate, now)
    written = loaded + built + build_sources_status(spark, lake, gate, configured)
    if failed:
        raise SourcesFailed(f"Kept the other sources; these failed: {', '.join(failed)}")
    return written

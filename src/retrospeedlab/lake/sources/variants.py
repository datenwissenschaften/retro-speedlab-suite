from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from itertools import groupby

import httpx
import numpy as np
from experimentation_toolkit import ArmEvidence, thompson_allocation
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, LongType, StringType, StructField, StructType, TimestampType

from retrospeedlab.lake.lake.tables import exists, read
from retrospeedlab.lake.lake.write import replace_counted
from retrospeedlab.lake.quality.gate import Gate
from retrospeedlab.lake.settings import LakeSettings
from retrospeedlab.lake.sources.catalog import SILVER_VARIANTS, VARIANT_SCORES
from retrospeedlab.lake.sources.http import get_json
from retrospeedlab.lake.sources.record import SourceRecord
from retrospeedlab.lake.sources.settings import UmamiSettings
from retrospeedlab.lake.sources.umami import signed_in, week

CAMPAIGN = "utmCampaign"
CONTENT = "utmContent"
# each variant is one published link, so its rate is the visitors one link brings
LINK = 1.0
NO_FLOOR = 0.0
DRAWS = 4000
FRESH = timedelta(days=2)
SCORES = StructType(
    [
        StructField("campaign", StringType(), False),
        StructField("content", StringType(), False),
        StructField("visitors", LongType(), False),
        StructField("share", DoubleType(), False),
        StructField("rate_mean", DoubleType(), False),
        StructField("rate_lower", DoubleType(), False),
        StructField("rate_upper", DoubleType(), False),
        StructField("measured_at", TimestampType(), False),
        StructField("computed_at", TimestampType(), False),
    ]
)


@dataclass(frozen=True, slots=True)
class Variant:
    campaign: str
    content: str
    visitors: int

    @property
    def record(self) -> SourceRecord:
        return SourceRecord(f"{self.campaign}/{self.content}", asdict(self))


def visitors_by(session: httpx.Client, website: str, query: dict[str, int | str]) -> dict[str, int]:
    return {row["x"]: int(row["y"]) for row in get_json(session, f"/websites/{website}/metrics", query)}


def umami_variants(settings: UmamiSettings, now: datetime) -> list[Variant]:
    window = week(now)
    with signed_in(settings) as session:
        campaigns = visitors_by(session, settings.website, {**window, "type": CAMPAIGN})
        return [
            Variant(campaign, content, visitors)
            for campaign in campaigns
            for content, visitors in visitors_by(
                session, settings.website, {**window, "type": CONTENT, CAMPAIGN: campaign}
            ).items()
        ]


def evidence_of(variant: Variant) -> ArmEvidence:
    return ArmEvidence(arm=variant.content, reward=variant.visitors, events=variant.visitors, exposure=LINK)


def scored(variants: list[Variant], rng: np.random.Generator) -> list[tuple[Variant, float, float, float, float]]:
    ordered = sorted(variants, key=lambda variant: (variant.campaign, variant.content))
    rows: list[tuple[Variant, float, float, float, float]] = []
    for _, topic in groupby(ordered, key=lambda variant: variant.campaign):
        arms = list(topic)
        evidence = [evidence_of(arm) for arm in arms]
        allocated = thompson_allocation(evidence, minimum_share=NO_FLOOR, prior_exposure=LINK, draws=DRAWS, rng=rng)
        rows += [
            (arm, score.share, score.rate_mean, score.rate_lower, score.rate_upper)
            for arm, score in zip(arms, allocated, strict=True)
        ]
    return rows


def build_variant_scores(spark: SparkSession, lake: LakeSettings, gate: Gate, now: datetime) -> int:
    if not exists(spark, SILVER_VARIANTS, lake):
        return 0
    fresh = read(spark, SILVER_VARIANTS, lake).where(F.col("measured_at") >= F.lit(now - FRESH)).collect()
    measured = {(row["campaign"], row["content"]): row["measured_at"] for row in fresh}
    variants = [Variant(row["campaign"], row["content"], row["visitors"]) for row in fresh]
    rows = [
        (variant.campaign, variant.content, variant.visitors, *score, measured[variant.campaign, variant.content], now)
        for variant, *score in scored(variants, np.random.default_rng())
    ]
    return replace_counted(VARIANT_SCORES, lake, spark.createDataFrame(rows, SCORES), gate)

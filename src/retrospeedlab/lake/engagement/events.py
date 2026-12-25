from datetime import datetime, timedelta

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F
from pyspark.sql.types import LongType, MapType, StringType, StructField, StructType

from retrospeedlab import topics
from retrospeedlab.lake.engagement.channel import TWITCH_CHANNEL
from retrospeedlab.lake.engagement.stream import STREAM_SCENES, exposure_outcomes, exposure_rows
from retrospeedlab.lake.promotion.preferences import promotion_decisions
from retrospeedlab.lake.stream.rows import field, newest

ARMS = ("fixed", "adaptive", "holdout")
RANK_VIEW = "rank-view"
RANK_CLICK = "rank-click"
RANK_START = "rank-start"
# the ranked surfaces whose click leads to a game, so a game started after it scores the item's plays
STARTED_SURFACES = ("games_cards", "home_sections")
STREAM_GAMES = "stream_games"
PROMOTION = "promotion"
PROMOTION_DRAFTS = topics.PROMOTION_DRAFTS
PROMOTION_METRICS = topics.PROMOTION_METRICS
PROMOTION_VARIANTS = "promotion_variants"
FIXED = "fixed"
BLUESKY = "bluesky"
YOUTUBE = "youtube"
VIEWS_AFTER_HOURS = 48
PUBLISHED = "published"
DIMENSIONS = "map<string,string>"
SEPARATOR = r"\|"
VARIANT_GOAL = "variant-goal"
STARTED = "started"
PLAYS = "plays"
# the dimension whose arm a post's link to the games site carries last in utm_content
LINKED = {BLUESKY: "cta", YOUTUBE: "ending"}
CELLS = StructType(
    [
        StructField("site", StringType(), False),
        StructField("event", StringType(), False),
        StructField("hour", StringType(), False),
        StructField("cells", MapType(StringType(), LongType()), False),
    ]
)
COLUMNS = ("surface", "item", "arm", "hour", "exposures", "outcomes")


def umami_cells(records: DataFrame) -> DataFrame:
    parsed = records.select(F.from_json("body", CELLS).alias("body"))
    return parsed.select(
        "body.event",
        F.to_timestamp("body.hour").alias("hour"),
        F.explode("body.cells").alias("cell", "total"),
    ).withColumn("parts", F.split("cell", SEPARATOR))


def umami_events(records: DataFrame) -> DataFrame:
    events = (RANK_VIEW, RANK_CLICK, RANK_START)
    cells = umami_cells(records).where(F.col("event").isin(*events) & (F.size("parts") == 3))
    tallied = cells.select(
        F.col("parts")[0].alias("surface"),
        F.col("parts")[1].alias("arm"),
        F.col("parts")[2].alias("item"),
        "hour",
        *(F.when(F.col("event") == event, F.col("total")).otherwise(0).alias(event) for event in events),
    ).where(F.col("arm").isin(*ARMS))
    played = tallied.where(F.col("surface").isin(*STARTED_SURFACES)).select(
        F.concat(F.col("surface"), F.lit(f"_{PLAYS}")).alias("surface"),
        "arm",
        "item",
        "hour",
        F.col(RANK_VIEW).alias("views"),
        F.col(RANK_START).alias("outcomes"),
    )
    clicked = tallied.select(
        "surface", "arm", "item", "hour", F.col(RANK_VIEW).alias("views"), F.col(RANK_CLICK).alias("outcomes")
    )
    totals = (
        clicked.unionByName(played)
        .groupBy("surface", "item", "arm", "hour")
        .agg(F.sum("views").cast("double").alias("views"), F.sum("outcomes").cast("double").alias("outcomes"))
    )
    return totals.withColumn("exposures", F.greatest("views", "outcomes")).select(*COLUMNS)


def stream_events(exposures: DataFrame) -> DataFrame:
    games = exposures.where((F.col("surface") == STREAM_SCENES) & F.col("game").isNotNull()).withColumns(
        {"surface": F.lit(STREAM_GAMES), "item": F.col("game")}
    )
    return (
        exposures.unionByName(games)
        .withColumn("hour", F.date_trunc("hour", "minute"))
        .groupBy("surface", "item", "arm", "hour")
        .agg(F.sum("weight").alias("exposures"), F.sum("messages").alias("outcomes"))
        .select(*COLUMNS)
    )


def counted(name: str) -> Column:
    return F.coalesce(field(name).cast("double"), F.lit(0.0))


def promotion_events(events: DataFrame) -> DataFrame:
    keyed = events.withColumn("draft", F.col("key"))
    drafts = newest(keyed.where(F.col("topic") == PROMOTION_DRAFTS), ["draft"]).select(
        "draft", F.to_timestamp(field("published")).alias("published")
    )
    metrics = newest(keyed.where(F.col("topic") == PROMOTION_METRICS), ["draft"]).select(
        "draft",
        field("kind").alias("item"),
        (counted("likes") + counted("reposts") + counted("replies")).alias("outcomes"),
    )
    posts = metrics.join(drafts.where(F.col("published").isNotNull()), "draft")
    return (
        posts.withColumns({"surface": F.lit(PROMOTION), "arm": F.lit(FIXED), "hour": F.date_trunc("hour", "published")})
        .groupBy("surface", "item", "arm", "hour")
        .agg(F.count("*").cast("double").alias("exposures"), F.sum("outcomes").alias("outcomes"))
        .select(*COLUMNS)
    )


def decision_events(decisions: DataFrame) -> DataFrame:
    return (
        decisions.withColumns(
            {
                "surface": F.lit(PROMOTION_VARIANTS),
                "item": F.concat_ws(":", "channel", F.col("variant").cast("string")),
                "arm": F.lit(FIXED),
                "hour": F.date_trunc("hour", "decided_at"),
            }
        )
        .groupBy("surface", "item", "arm", "hour")
        .agg(F.count("*").cast("double").alias("exposures"), F.sum(F.col("approved").cast("double")).alias("outcomes"))
        .select(*COLUMNS)
    )


def bluesky_posts(events: DataFrame) -> DataFrame:
    drafts = newest(events.where(F.col("topic") == PROMOTION_DRAFTS), ["key"])
    published = drafts.where((field("channel") == BLUESKY) & (field("status") == PUBLISHED))
    return published.select(
        F.element_at(F.split(field("url"), "/"), -1).alias("post"),
        F.from_json(field("copy.dimensions"), DIMENSIONS).alias("dimensions"),
        F.to_timestamp(field("published")).alias("published"),
    ).where(F.col("dimensions").isNotNull())


def dimension_events(events: DataFrame, posts: DataFrame) -> DataFrame:
    measured = posts.where(F.col("engagement_24h").isNotNull() & (F.col("followers_24h") > 0))
    audience = measured.agg(F.max("followers_24h").alias("audience"))
    engaged = bluesky_posts(events).join(measured, "post").crossJoin(audience)
    return (
        engaged.select(
            F.explode("dimensions").alias("dimension", "item"),
            (F.col("followers_24h") / F.col("audience")).alias("exposures"),
            F.col("engagement_24h").cast("double").alias("outcomes"),
            F.date_trunc("hour", "published").alias("hour"),
        )
        .withColumns({"surface": F.concat(F.lit(f"{BLUESKY}_"), "dimension"), "arm": F.lit(FIXED)})
        .groupBy("surface", "item", "arm", "hour")
        .agg(F.sum("exposures").alias("exposures"), F.sum("outcomes").alias("outcomes"))
        .select(*COLUMNS)
    )


def short_dimension_events(events: DataFrame) -> DataFrame:
    keyed = events.withColumn("draft", F.col("key"))
    drafts = newest(keyed.where(F.col("topic") == PROMOTION_DRAFTS), ["draft"])
    shorts = drafts.where((field("channel") == YOUTUBE) & (field("status") == PUBLISHED)).select(
        "draft",
        F.from_json(field("copy.dimensions"), DIMENSIONS).alias("dimensions"),
        F.to_timestamp(field("published")).alias("published"),
    )
    metrics = keyed.where(F.col("topic") == PROMOTION_METRICS).select(
        "draft", F.to_timestamp(field("measured")).alias("measured"), counted("views").alias("views")
    )
    settled = metrics.join(shorts.where(F.col("dimensions").isNotNull()), "draft").where(
        F.col("measured") >= F.col("published") + F.expr(f"INTERVAL {VIEWS_AFTER_HOURS} HOURS")
    )
    first = Window.partitionBy("draft").orderBy("measured")
    measured = settled.withColumn("order", F.row_number().over(first)).where(F.col("order") == 1)
    return (
        measured.select(
            F.explode("dimensions").alias("dimension", "item"),
            F.lit(1.0).alias("exposures"),
            F.col("views").alias("outcomes"),
            F.date_trunc("hour", "published").alias("hour"),
        )
        .withColumns({"surface": F.concat(F.lit(f"{YOUTUBE}_"), "dimension"), "arm": F.lit(FIXED)})
        .groupBy("surface", "item", "arm", "hour")
        .agg(F.sum("exposures").alias("exposures"), F.sum("outcomes").alias("outcomes"))
        .select(*COLUMNS)
    )


def play_events(records: DataFrame, events: DataFrame, since: datetime) -> DataFrame:
    drafts = newest(events.where(F.col("topic") == PROMOTION_DRAFTS), ["key"])
    linked = F.create_map(*(F.lit(part) for pair in LINKED.items() for part in pair))[field("channel")]
    posts = (
        drafts.where(field("channel").isin(*LINKED) & (field("status") == PUBLISHED))
        .select(
            F.concat_ws("_", field("channel"), linked).alias("dimension"),
            F.from_json(field("copy.dimensions"), DIMENSIONS)[linked].alias("item"),
            F.to_timestamp(field("published")).alias("published"),
        )
        .where(F.col("item").isNotNull())
        .groupBy("dimension", "item")
        # the cells count plays per hour, not per post, so a window's plays join the newest post of its arm
        .agg(F.count("*").cast("double").alias("exposures"), F.date_trunc("hour", F.max("published")).alias("hour"))
    )
    started = (
        umami_cells(records)
        .where((F.col("event") == VARIANT_GOAL) & (F.size("parts") == 3) & (F.col("parts")[2] == STARTED))
        .where(F.col("hour") >= F.lit(since))
        .groupBy(F.col("parts")[0].alias("dimension"), F.col("parts")[1].alias("item"))
        .agg(F.sum("total").cast("double").alias("outcomes"))
    )
    return posts.join(started, ["dimension", "item"], "left").select(
        F.concat_ws("_", "dimension", F.lit(PLAYS)).alias("surface"),
        "item",
        F.lit(FIXED).alias("arm"),
        "hour",
        "exposures",
        F.coalesce("outcomes", F.lit(0.0)).alias("outcomes"),
    )


def channel_events(outcomes: DataFrame) -> DataFrame:
    return (
        outcomes.withColumns({"surface": F.lit(TWITCH_CHANNEL), "hour": F.date_trunc("hour", "started_at")})
        .groupBy("surface", "item", "arm", "hour")
        .agg(F.sum("hours").alias("exposures"), F.sum(F.greatest("new_followers", F.lit(0.0))).alias("outcomes"))
        .select(*COLUMNS)
    )


def engagement_events(
    records: DataFrame,
    events: DataFrame,
    chat: DataFrame,
    channel: DataFrame,
    posts: DataFrame,
    now: datetime,
    days: int,
) -> DataFrame:
    since = now - timedelta(days=days)
    recent = events.where(F.col("event_at") >= F.lit(since))
    watched = exposure_outcomes(exposure_rows(recent).where(F.col("surface") != TWITCH_CHANNEL), chat)
    found = (
        umami_events(records)
        .unionByName(stream_events(watched))
        .unionByName(promotion_events(recent))
        .unionByName(decision_events(promotion_decisions(recent)))
        .unionByName(channel_events(channel))
        .unionByName(dimension_events(recent, posts))
        .unionByName(short_dimension_events(recent))
        .unionByName(play_events(records, recent, since))
    )
    return found.where((F.col("hour") >= F.lit(since)) & (F.col("exposures") > 0))

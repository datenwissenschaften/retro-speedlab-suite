from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

from retrospeedlab.experiments import BLOCK_MINUTES, EXPERIMENTS, HOLDOUT_SHARE
from retrospeedlab.lake.engagement.analysis import AB, HOLDOUT, Arms, Finding, mean_finding, rate_finding
from retrospeedlab.lake.engagement.events import umami_cells
from retrospeedlab.lake.engagement.stream import SECONDS_PER_MINUTE, STREAM_SCENES, exposure_minutes
from retrospeedlab.lake.settings import EngagementSettings

BETA = "beta"
ADAPTIVE = "adaptive"
VARIANT_VIEW = "variant-view"
VARIANT_GOAL = "variant-goal"
EVEN = 0.5


def assigned_hours(compared: DataFrame) -> DataFrame:
    per_arm = compared.groupBy("surface", "arm", "hour").agg(
        F.sum("outcomes").alias("outcomes"), F.sum("exposures").alias("exposures")
    )
    # the hour is the assignment unit; a ranking the stream still shows past the hour adds minutes of the other arm
    largest = Window.partitionBy("surface", "hour").orderBy(F.desc("exposures"), "arm")
    owner = per_arm.withColumn("order", F.row_number().over(largest)).where(F.col("order") == 1)
    return owner.select("surface", "arm", "hour", (F.col("outcomes") / F.col("exposures")).alias("rate"))


def holdout_findings(events: DataFrame, settings: EngagementSettings) -> list[Finding]:
    compared = events.where(F.col("arm").isin(HOLDOUT, ADAPTIVE))
    totals = {
        (row["surface"], row["arm"]): (round(row["outcomes"]), round(row["exposures"]))
        for row in compared.groupBy("surface", "arm")
        .agg(F.sum("outcomes").alias("outcomes"), F.sum("exposures").alias("exposures"))
        .collect()
    }
    hourly = assigned_hours(compared).collect()
    findings: list[Finding] = []
    for surface, configured in settings.surfaces.items():
        if not configured.holdout:
            continue
        arms = Arms(f"holdout_{surface}", HOLDOUT, HOLDOUT, ADAPTIVE, HOLDOUT_SHARE)
        if configured.family == BETA:
            held = totals[(surface, HOLDOUT)] if (surface, HOLDOUT) in totals else (0, 0)
            learned = totals[(surface, ADAPTIVE)] if (surface, ADAPTIVE) in totals else (0, 0)
            findings.append(rate_finding(arms, configured.metric, True, held, learned, settings.min_exposures))
            continue
        rates = {
            arm: [row["rate"] for row in hourly if row["surface"] == surface and row["arm"] == arm]
            for arm in (HOLDOUT, ADAPTIVE)
        }
        findings.append(
            mean_finding(arms, configured.metric, True, rates[HOLDOUT], rates[ADAPTIVE], settings.min_hours)
        )
    return findings


def site_findings(records: DataFrame, settings: EngagementSettings) -> list[Finding]:
    cells = umami_cells(records).where(F.col("event").isin(VARIANT_VIEW, VARIANT_GOAL))
    counted = {
        (row["event"], row["cell"]): row["total"]
        for row in cells.groupBy("event", "cell").agg(F.sum("total").alias("total")).collect()
    }

    def count(event: str, cell: str) -> int:
        return int(counted[(event, cell)]) if (event, cell) in counted else 0

    findings: list[Finding] = []
    for name, experiment in EXPERIMENTS.items():
        if experiment.scope != "visit":
            continue
        arms = Arms(name, AB, *experiment.variants, EVEN)
        for index, goal in enumerate(experiment.goals):
            sides = [
                (count(VARIANT_GOAL, f"{name}|{variant}|{goal}"), count(VARIANT_VIEW, f"{name}|{variant}"))
                for variant in experiment.variants
            ]
            control, treatment = [(hits, max(views, hits)) for hits, views in sides]
            findings.append(rate_finding(arms, f"{goal}_rate", index == 0, control, treatment, settings.min_exposures))
    return findings


def stream_blocks(minutes: DataFrame, experiment: str, block_minutes: int) -> DataFrame:
    block = F.floor(F.unix_timestamp("minute") / (block_minutes * SECONDS_PER_MINUTE))
    chosen = minutes.where(F.col("variants")[experiment].isNotNull()).withColumn("block", block)
    shown = chosen.groupBy("block", F.col("variants")[experiment].alias("variant")).agg(F.sum("weight").alias("shown"))
    # the block is the assignment unit; a scene still running from the block before carries that block's variant
    longest = Window.partitionBy("block").orderBy(F.desc("shown"), "variant")
    owner = shown.withColumn("order", F.row_number().over(longest)).where(F.col("order") == 1)
    measured = chosen.groupBy("block").agg(
        F.avg("viewers").alias("average_viewers"),
        F.sum(F.coalesce("messages", F.lit(0.0)) * F.col("weight")).alias("chat_messages_per_block"),
        (F.max_by("followers", "minute") - F.min_by("followers", "minute")).alias("new_followers_per_block"),
    )
    return measured.join(owner.select("block", "variant"), "block")


def stream_minutes(exposures: DataFrame, twitch: DataFrame, chat: DataFrame) -> DataFrame:
    scenes = exposure_minutes(exposures.where(F.col("surface") == STREAM_SCENES))
    return scenes.join(twitch, "minute", "left").join(chat, "minute", "left")


def stream_findings(
    exposures: DataFrame, twitch: DataFrame, chat: DataFrame, settings: EngagementSettings
) -> list[Finding]:
    minutes = stream_minutes(exposures, twitch, chat).cache()
    findings: list[Finding] = []
    for name, experiment in EXPERIMENTS.items():
        if experiment.scope != "time":
            continue
        arms = Arms(name, AB, *experiment.variants, EVEN)
        blocks = stream_blocks(minutes, name, BLOCK_MINUTES).collect()
        for index, metric in enumerate(experiment.goals):
            control, treatment = (
                [float(row[metric]) for row in blocks if row["variant"] == variant and row[metric] is not None]
                for variant in experiment.variants
            )
            findings.append(mean_finding(arms, metric, index == 0, control, treatment, settings.min_blocks))
    minutes.unpersist()
    return findings

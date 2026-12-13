from datetime import UTC, datetime

import msgspec

from retrospeedlab.docs_site.cells import Bar, Tile, pill
from retrospeedlab.docs_site.experiments import (
    bandit_table,
    experiments_tile,
    lab_experiments_table,
    promotion_dimensions_table,
    shorts_variants_table,
)
from retrospeedlab.docs_site.payloads import (
    EngagementExperiment,
    ExperimentMetric,
    LabExperiment,
    PromotionDimension,
    PromotionVariant,
)

AT = datetime(2026, 11, 15, 20, 0, tzinfo=UTC)
NOW = datetime(2026, 11, 15, 23, 0, tzinfo=UTC)
TITLES = {"blinkwisp": "Blinkwisp"}
replace = msgspec.structs.replace


def metric(enough: bool, verdict: str) -> ExperimentMetric:
    def judged(value: float) -> float | None:
        return value if enough else None

    return ExperimentMetric(
        metric="crossing_rate",
        control_n=20,
        treatment_n=14,
        enough=enough,
        control_estimate=judged(0.1),
        treatment_estimate=judged(0.25),
        ci_lower=judged(0.05),
        ci_upper=judged(0.25),
        confidence=judged(0.95),
        p_value=judged(0.01),
        verdict=verdict,
        holm_p=judged(0.02),
    )


def experiment(enough: bool, verdict: str) -> LabExperiment:
    return LabExperiment(game="blinkwisp", changed_at=AT, metrics=[metric(enough, verdict)])


def comparison(name: str, verdict: str) -> EngagementExperiment:
    return EngagementExperiment(
        experiment=name,
        metric="average_viewers",
        control="current",
        treatment="explainer",
        control_n=600,
        treatment_n=600,
        control_estimate=None,
        treatment_estimate=None,
        effect=None,
        ci_lower=None,
        ci_upper=None,
        confidence=None,
        verdict=verdict,
    )


def test_a_judged_lab_change_shows_a_row_per_metric_and_an_unjudged_one_its_hours_so_far() -> None:
    table = lab_experiments_table([experiment(True, "better"), experiment(False, "not enough data yet")], TITLES, NOW)
    assert table.rows == [
        [
            "Blinkwisp",
            "3 h ago",
            "Attempts that crossed into a new state",
            pill("better"),
            "10.0% → 25.0%",
            "95% interval +5.0% to +25.0%",
            "0.020",
        ],
        [
            "Blinkwisp",
            "3 h ago",
            "—",
            pill("not enough data yet"),
            "20 h before, 14 h after",
            "needs 12 h each side",
            "—",
        ],
    ]
    assert table.takeaway == "1 of 2 lab changes moved a metric clearly: 1 for the better, 0 for the worse."


def test_the_lab_changes_say_when_none_has_a_clear_effect_yet() -> None:
    judged = lab_experiments_table([experiment(True, "no clear change")], TITLES, NOW)
    assert judged.takeaway == "None of the 1 lab changes has a clear effect yet."
    assert lab_experiments_table([], TITLES, NOW).takeaway is None


def test_the_experiments_tile_counts_lab_changes_and_distinct_tests_and_those_with_a_clear_effect() -> None:
    tile = experiments_tile(
        [experiment(True, "worse"), experiment(True, "no clear change")],
        [
            comparison("title_style", "no clear change"),
            comparison("title_style", "better"),
            comparison("cta", "gathering data"),
        ],
    )
    assert tile == Tile("Experiments", "4", "2 with a clear effect")


def test_the_search_bandit_shows_only_once_it_has_enough_turns_with_its_verdict_in_words() -> None:
    bandit = replace(metric(True, "better"), metric="frames_saved_per_hour")
    assert bandit_table(bandit).rows == [
        ["Frames saved per searched hour", pill("better"), "0.1 → 0.3", "95% interval +0.1 to +0.3", "0.010"]
    ]
    assert bandit_table(bandit).takeaway == "14 bandit turns against 20 held out: better."
    assert bandit_table(replace(bandit, enough=False)).rows == []
    assert (bandit_table(None).rows, bandit_table(None).takeaway) == ([], None)


def test_the_promotion_choices_show_a_share_bar_and_the_strongest_lean() -> None:
    def dimension(name: str, value: str, share: float) -> PromotionDimension:
        return PromotionDimension(
            dimension=name, value=value, posts=4, per_post=7.5, lower=5.25, upper=9.75, share=share
        )

    table = promotion_dimensions_table([dimension("hook", "question", 0.4), dimension("cta", "play", 0.68)])
    assert table.rows[0] == ["hook", "question", "4.0", "7.5 (5.3–9.8)", Bar("40.0%", 0.4)]
    assert table.takeaway == 'The strongest lean: "play" as call to action, in 68.0% of the next posts.'


def test_the_variants_show_their_kind_reach_per_dollar_with_intervals_and_the_best_one_by_likes() -> None:
    def variant(number: int, likes: float | None) -> PromotionVariant:
        return PromotionVariant(
            channel="youtube",
            kind="spotlight",
            variant=number,
            drafts=3,
            views_per_dollar=2000,
            views_lower=1500.4,
            views_upper=2600,
            likes_per_dollar=likes,
            likes_lower=None,
            likes_upper=None,
        )

    table = shorts_variants_table([variant(1, 12), variant(2, 30), variant(3, None)])
    assert table.rows[2] == ["YouTube", "spotlight", "3", "3", "2,000 (1,500–2,600)", "—"]
    assert table.takeaway == "Variant 2 of the spotlight drafts on YouTube draws the most likes per dollar."
    assert shorts_variants_table([variant(3, None)]).takeaway is None

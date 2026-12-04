import msgspec

from retrospeedlab.docs_site.cells import pill
from retrospeedlab.docs_site.engagement import (
    decision_label,
    effect_label,
    engagement_table,
    estimates_label,
    exposure_label,
    metric_label,
    plan_table,
    sample_label,
)
from retrospeedlab.docs_site.payloads import EngagementExperiment, PlannedExperiment

ROW = EngagementExperiment(
    experiment="holdout_home_games",
    metric="click_rate",
    control="holdout",
    treatment="adaptive",
    control_n=1200,
    treatment_n=8800,
    control_estimate=0.05,
    treatment_estimate=0.06,
    effect=0.01,
    ci_lower=-0.004,
    ci_upper=0.024,
    confidence=0.95,
    verdict="no clear change",
)
PLANNED = PlannedExperiment(
    experiment="cta_copy",
    surface="site",
    status="running",
    metric="click_rate",
    exposures_per_week=17.4,
    gathered_per_arm=34,
    needed_per_arm=4000,
    weeks_to_decision=None,
)
replace = msgspec.structs.replace


def test_an_engagement_comparison_names_the_metric_both_estimates_and_the_effect_in_points() -> None:
    assert metric_label(ROW.metric) == "click rate"
    assert estimates_label(ROW) == "holdout 5.0% · adaptive 6.0%"
    assert effect_label(ROW) == "+1.0 pts (95% interval -0.4 pts to +2.4 pts)"


def test_a_holdout_still_gathering_data_shows_its_sample_so_far() -> None:
    gathering = replace(ROW, control_estimate=None, effect=None, verdict="gathering data")
    assert estimates_label(gathering) == "holdout · adaptive: 10,000 so far"
    assert effect_label(gathering) == "—"


def test_a_planned_test_shows_its_audience_its_data_and_the_weeks_to_a_decision() -> None:
    assert exposure_label(PLANNED) == "17 visits a week"
    assert exposure_label(replace(PLANNED, surface="music")) == "17 game plays a week"
    assert sample_label(PLANNED) == "34 of 4,000 per arm"
    assert decision_label(PLANNED) == "not at this traffic"
    assert decision_label(replace(PLANNED, weeks_to_decision=2.2)) == "about 3 weeks"
    assert decision_label(replace(PLANNED, weeks_to_decision=0)) == "enough data now"
    assert decision_label(replace(PLANNED, status="decided")) == "decided"


def test_the_engagement_table_shows_a_verdict_pill_per_comparison_and_whether_any_has_a_clear_winner() -> None:
    table = engagement_table([ROW])
    assert table.rows == [
        [
            "Holdout home games",
            "click rate",
            "holdout 5.0% · adaptive 6.0%",
            "+1.0 pts (95% interval -0.4 pts to +2.4 pts)",
            pill("no clear change"),
        ]
    ]
    assert table.takeaway == "No clear winner yet across 1 comparison."
    assert engagement_table([ROW, replace(ROW, verdict="better")]).takeaway == "1 of 2 comparisons show a clear effect."


def test_the_plan_table_shows_a_row_per_planned_test_and_how_many_run_now() -> None:
    table = plan_table([PLANNED, replace(PLANNED, status="queued")])
    assert table.rows[0] == [
        "Cta copy",
        pill("running"),
        "click rate",
        "17 visits a week",
        "34 of 4,000 per arm",
        "not at this traffic",
    ]
    assert table.takeaway == "1 of 2 tests run now; none can decide at this traffic yet."
    soon = plan_table([replace(PLANNED, weeks_to_decision=2.2)])
    assert soon.takeaway == "1 of 1 tests run now; the soonest decides in about 3 weeks."
    assert plan_table([replace(PLANNED, weeks_to_decision=0)]).takeaway == "1 of 1 tests run now; 1 can decide now."

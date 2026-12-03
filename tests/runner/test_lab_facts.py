from typing import Any

from retrospeedlab.runner.lab.facts import dropoff_facts, roi_facts


def level(index: int, name: str | None, reached: int, share: float) -> dict[str, Any]:
    return {
        "level_index": index,
        "level": name,
        "reached": reached,
        "ended": round(reached * share),
        "ended_share": share,
        "human_median_frames": 900,
        "ai_frames": None,
        "humans": 1,
    }


def run(stamp: str, harm: bool | None) -> dict[str, Any]:
    return {
        "stamp": stamp,
        "outcome": "deployed",
        "cost_usd": 2.0,
        "frames_saved": 600.0,
        "harm_flagged": harm,
        "harm_after_hours": 5 if harm else None,
    }


def test_the_lab_hears_the_levels_where_most_humans_give_up() -> None:
    levels = [level(0, "Stage 1", 30, 0.2), level(1, None, 24, 0.5), level(2, "Boss", 12, 0.25)]
    dropoff = {"enough": True, "runs": 30, "won": 9, "levels": levels}
    facts = dropoff_facts(dropoff)
    assert facts[0] == "- 30 human campaign runs counted, 9 won."
    assert facts[1].startswith("- level 2: 50% of the 24 runs that reached it ended there")
    assert "humans' median 15.0 s, the AI's split unknown" in facts[1]
    assert facts[2].startswith("- Boss: 25%")
    assert dropoff_facts({"enough": False, "runs": 3, "won": 0, "levels": []})[0].startswith("- Not enough")


def test_the_lab_hears_its_roi_and_which_changes_were_flagged_as_harmful() -> None:
    per_dollar = {"value": 300.0, "lower": 120.0, "upper": 480.0}
    lab = {"enough": True, "measured": 2, "frames_per_dollar": per_dollar, "runs": [run("a", False), run("b", True)]}
    facts = roi_facts({"lab": lab})
    assert facts[0] == "- 300 frames saved per dollar over 2 measured changes (95% interval 120 to 480)."
    assert facts[2] == "- Lab run b (deployed): $2.00, 600 frames saved, flagged as harmful after 5 searched hours."
    assert roi_facts(None) == ["- The lab's ROI could not be read."]

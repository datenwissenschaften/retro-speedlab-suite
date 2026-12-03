from typing import Any

import httpx
from loguru import logger

TIMEOUT_SECONDS = 10.0
FRAME_RATE = 60.0
TOP_LEVELS = 3
RECENT_RUNS = 3
PERCENT = 100


def fetched(url: str, path: str) -> dict[str, Any] | None:
    try:
        response = httpx.get(f"{url}{path}", timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
    except httpx.HTTPError as error:
        logger.warning(f"The lab context has no {path}: {error}")
        return None
    return response.json()


def seconds(frames: int | None) -> str:
    return "unknown" if frames is None else f"{frames / FRAME_RATE:.1f} s"


def level_fact(level: dict[str, Any]) -> str:
    name = level["level"] if level["level"] is not None else f"level {level['level_index'] + 1}"
    share = round(level["ended_share"] * PERCENT)
    times = f"humans' median {seconds(level['human_median_frames'])}, the AI's split {seconds(level['ai_frames'])}"
    return f"- {name}: {share}% of the {level['reached']} runs that reached it ended there ({times})."


def dropoff_facts(dropoff: dict[str, Any] | None) -> list[str]:
    if dropoff is None or not dropoff["enough"]:
        return ["- Not enough human campaign runs are counted yet to say where humans give up."]
    hardest = sorted(dropoff["levels"], key=lambda level: level["ended_share"], reverse=True)[:TOP_LEVELS]
    return [f"- {dropoff['runs']} human campaign runs counted, {dropoff['won']} won.", *map(level_fact, hardest)]


def run_fact(run: dict[str, Any]) -> str:
    cost = "no traced cost" if run["cost_usd"] is None else f"${run['cost_usd']:.2f}"
    saved = "not measured yet" if run["frames_saved"] is None else f"{run['frames_saved']:.0f} frames saved"
    flagged = run["harm_flagged"]
    harm = f", flagged as harmful after {run['harm_after_hours']} searched hours" if flagged else ""
    return f"- Lab run {run['stamp']} ({run['outcome']}): {cost}, {saved}{harm}."


def roi_facts(roi: dict[str, Any] | None) -> list[str]:
    if roi is None:
        return ["- The lab's ROI could not be read."]
    lab = roi["lab"]
    recent = [run_fact(run) for run in lab["runs"][-RECENT_RUNS:]]
    per_dollar = lab["frames_per_dollar"]
    if not lab["enough"] or per_dollar is None:
        return ["- Not enough measured lab changes yet for a frames-per-dollar number.", *recent]
    interval = f"95% interval {per_dollar['lower']:.0f} to {per_dollar['upper']:.0f}"
    headline = (
        f"- {per_dollar['value']:.0f} frames saved per dollar over {lab['measured']} measured changes ({interval})."
    )
    return [headline, *recent]


def lab_facts(url: str, slug: str) -> str:
    dropoff = dropoff_facts(fetched(url, f"/lakehouse/dropoff/{slug}"))
    roi = roi_facts(fetched(url, f"/lakehouse/roi/{slug}"))
    return "\n".join(["Where humans give up:", *dropoff, "Lab ROI:", *roi])

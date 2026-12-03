from datetime import UTC, datetime

from retrospeedlab.backend.live.speedrun import Speedrun
from retrospeedlab.backend.narration.moment import Moment, read_moment

IDLE = {"active": False, "until": None, "work_until": None}
WORKING = {
    "active": True,
    "until": "2026-10-29T15:00:00+00:00",
    "work_until": "2026-10-29T14:45:00+00:00",
    "phase": "working",
    "agents": {
        "claude": {
            "actions": [],
            "changes": {"commits": 1, "subjects": ["Jump the Tower2 gap"], "files": 1, "added": 3, "removed": 1},
        }
    },
    "duel": None,
}
STUCK = {"state": "Tower2", "since": "2026-10-29T14:19:22Z", "searches": 3}
FRAME_RATE = 60.0
START_FRAME = 161
PRACTICE = {
    "reached": "Level2",
    "pieces": 3,
    "frames": 900,
    "seconds": 15.0,
    "beaten": False,
    "loaded": True,
    "details": {"weight": 12},
}


def speedrun_metadata(segments: int, seconds: float, stuck: dict | None, lab: dict) -> dict:
    return {
        "speedrun": {
            "game": {
                "id": "pixel-pilgrim",
                "slug": "pixel-pilgrim",
                "number": 7,
                "title": "Pixel Pilgrim",
                "version": "1.0.0",
                "collection": "RetroSpeedLab24",
                "category": "Any%",
            },
            "frames": round(seconds * FRAME_RATE),
            "seconds": seconds,
            "frame_rate": FRAME_RATE,
            "timing": {
                "power_on_seconds": seconds,
                "start_seconds": seconds - START_FRAME / FRAME_RATE,
                "start_frame": START_FRAME,
            },
            "segments": [{"state": f"State{index}", "frames": 60} for index in range(segments)],
            "splits": [
                {"level": "Menu", "seconds": 2.69, "level_seconds": 2.69, "first_seconds": 2.69},
                {"level": "Level 1", "seconds": 64.69, "level_seconds": 62.0, "first_seconds": 71.2},
            ],
            "levels": [
                {"name": "Level 1", "states": ["Play", "Forest", "Tower", "Gate"]},
                {"name": "Level 2", "states": ["Level2", "Cave2", "Bridge2", "Tower2"]},
            ],
            "opening": "Menu",
            "reached": "Bridge2",
            "won": False,
            "searching": "Bridge2",
            "goals": {"Bridge2": "Cross the bridge"},
            "stuck": stuck,
            "movie": {
                "version": "abc123def456",
                "frames": round(seconds * FRAME_RATE),
                "seconds": seconds,
                "frame_rate": FRAME_RATE,
                "part": "Level 2",
                "segments": [
                    {"state": "Level2", "reached": "Cave2", "start_frame": index * 60, "frames": 60}
                    for index in range(segments)
                ],
            },
            "reel": [],
            "practice": {"Level 2": PRACTICE},
            "history": [{"at": "2026-11-04T10:48:33+00:00", "seconds": 307.1}],
            "closest": {"Tower2": 145},
            "milestones": [],
            "updated_at": datetime.now(UTC).isoformat(),
        },
        "lab_run": lab,
    }


def moment(segments: int, seconds: float, stuck: dict | None, lab: dict) -> Moment:
    metadata = speedrun_metadata(segments, seconds, stuck, lab)
    return read_moment(Speedrun.model_validate(metadata["speedrun"]), metadata)

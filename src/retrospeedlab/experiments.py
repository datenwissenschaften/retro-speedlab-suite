from dataclasses import dataclass
from enum import StrEnum

HOLDOUT_SHARE = 0.12
BLOCK_MINUTES = 30
STREAM_GOALS = ("chat_messages_per_block", "new_followers_per_block", "average_viewers")
MUSIC_GOALS = ("kept", "muted", "cleared")


class Scope(StrEnum):
    VISIT = "visit"
    TIME = "time"


@dataclass(frozen=True, slots=True)
class Experiment:
    scope: Scope
    variants: tuple[str, str]
    goals: tuple[str, ...]

    @property
    def control(self) -> str:
        return self.variants[0]


EXPERIMENTS = {
    "cta_copy": Experiment(Scope.VISIT, ("watch_live", "beat_the_ai"), ("click", "started")),
    "hero_text": Experiment(Scope.VISIT, ("current", "challenge"), ("click",)),
    "hero_play": Experiment(Scope.VISIT, ("play_free", "race_the_ai"), ("play", "started")),
    "win_dialog": Experiment(Scope.VISIT, ("current", "compact"), ("signin", "saved")),
    "music_comet_courier_r1": Experiment(Scope.VISIT, ("current", "express_lane"), MUSIC_GOALS),
    "play_button": Experiment(Scope.VISIT, ("current", "race"), ("play", "started")),
    "board_cta": Experiment(Scope.VISIT, ("current", "beat"), ("play", "started")),
    "share_text": Experiment(Scope.VISIT, ("result", "dare"), ("share",)),
    "challenge_line": Experiment(Scope.VISIT, ("beat_it", "race_ghost"), ("play", "won")),
    "title_style": Experiment(Scope.TIME, ("facts", "challenge"), STREAM_GOALS),
    "commentary_style": Experiment(Scope.TIME, ("current", "explainer"), STREAM_GOALS),
    "overlay_emphasis": Experiment(Scope.TIME, ("balanced", "highscore"), STREAM_GOALS),
}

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
    "cta_copy": Experiment(Scope.VISIT, ("watch_live", "beat_the_ai"), ("click", "started", "saved")),
    "hero_text": Experiment(Scope.VISIT, ("current", "challenge"), ("click", "started", "saved")),
    "hero_play": Experiment(Scope.VISIT, ("play_free", "race_the_ai"), ("play", "started", "saved")),
    "win_dialog": Experiment(Scope.VISIT, ("current", "compact"), ("signin", "saved")),
    "music_comet_courier_r1": Experiment(Scope.VISIT, ("current", "express_lane"), MUSIC_GOALS),
    "play_button": Experiment(Scope.VISIT, ("current", "race"), ("play", "started", "saved")),
    "board_cta": Experiment(Scope.VISIT, ("current", "beat"), ("play", "started", "saved")),
    "share_text": Experiment(Scope.VISIT, ("result", "dare"), ("share", "started", "saved")),
    "challenge_line": Experiment(Scope.VISIT, ("beat_it", "race_ghost"), ("play", "won")),
    "play_prompt": Experiment(Scope.VISIT, ("beat_ai", "dare"), ("play", "won")),
    "retry_line": Experiment(Scope.VISIT, ("continue", "my_split"), ("play", "won")),
    "save_level": Experiment(Scope.VISIT, ("save", "board"), ("saved",)),
    "weekly_line": Experiment(Scope.VISIT, ("my_time", "deadline"), ("play", "started", "saved")),
    "answer_style": Experiment(Scope.VISIT, ("rival", "coach"), ("play", "started", "saved")),
    "game_story": Experiment(Scope.VISIT, ("pitch", "story"), ("play", "started", "saved")),
    "title_style": Experiment(Scope.TIME, ("facts", "challenge"), STREAM_GOALS),
    "commentary_style": Experiment(Scope.TIME, ("current", "explainer"), STREAM_GOALS),
    "overlay_emphasis": Experiment(Scope.TIME, ("balanced", "highscore"), STREAM_GOALS),
    "story_intro": Experiment(Scope.TIME, ("off", "on"), STREAM_GOALS),
}


# how the owner's Discord names a test: what now shows, why it won, and each variant in plain words
@dataclass(frozen=True, slots=True)
class PlainName:
    now: str
    why: str
    variants: dict[str, str]


SITE_PLAY = "more people pressed play"
STREAM_WHY = "the stream did better with it"
PLAIN_NAMES = {
    "cta_copy": PlainName(
        "The main button now says {}",
        "more people clicked it",
        {"watch_live": "'Watch me live'", "beat_the_ai": "'Beat me'"},
    ),
    "hero_text": PlainName(
        "The top of my home page now reads {}",
        "more people clicked on from it",
        {
            "current": "'I build 8-bit games. Then I race them.'",
            "challenge": "'Think you can beat me at my own games?'",
        },
    ),
    "hero_play": PlainName(
        "The play button on my home page now says {}",
        SITE_PLAY,
        {"play_free": "'Play free'", "race_the_ai": "'Race me'"},
    ),
    "win_dialog": PlainName(
        "The win screen is now {}",
        "more winners signed in to save their time",
        {"current": "the full version", "compact": "the short version"},
    ),
    "music_comet_courier_r1": PlainName(
        "Comet Courier now plays {}",
        "more players kept the music on",
        {"current": "its old music", "express_lane": "the Express Lane take"},
    ),
    "play_button": PlainName(
        "The game buttons on my site now say {}",
        SITE_PLAY,
        {"current": "'Press START: <game>'", "race": "'Race me in <game>'"},
    ),
    "board_cta": PlainName(
        "The highscore buttons now say {}", SITE_PLAY, {"current": "'Race me'", "beat": "'Beat my time'"}
    ),
    "share_text": PlainName(
        "Shared runs now read {}",
        "more players shared their run",
        {"result": "as a plain result", "dare": "as a dare, 'Can you beat me?'"},
    ),
    "challenge_line": PlainName(
        "Challenge links now say {}",
        "more people played the challenge",
        {"beat_it": "'Think you can beat it?'", "race_ghost": "'Race <name>'s ghost'"},
    ),
    "play_prompt": PlainName(
        "The line above a game's board now says {}",
        SITE_PLAY,
        {"beat_ai": "'Beat the AI's <time>'", "dare": "'My record: <time>. Think you're faster?'"},
    ),
    "retry_line": PlainName(
        "After a lost run the line above a game's board now says {}",
        "more players tried again",
        {"continue": "'Game over on level <n>. Continue?'", "my_split": "'I clear it at <time>. Continue?'"},
    ),
    "save_level": PlainName(
        "After a lost run the save button now says {}",
        "more players saved how far they got",
        {"save": "'Save level <n>'", "board": "'Put level <n> on the board'"},
    ),
    "weekly_line": PlainName(
        "The weekly challenge on my games site now says {}",
        SITE_PLAY,
        {"my_time": "'My time: <time>'", "deadline": "'Beat my <time> by Sunday'"},
    ),
    "answer_style": PlainName(
        "Ask me anything now ends its answers with {}",
        SITE_PLAY,
        {"rival": "a teasing challenge", "coach": "a tip for beating my time"},
    ),
    "game_story": PlainName(
        "My game pages now open with {}",
        SITE_PLAY,
        {"pitch": "the game's pitch", "story": "the hero's room, my dare and their story"},
    ),
    "title_style": PlainName(
        "My stream titles now {}", STREAM_WHY, {"facts": "state the facts", "challenge": "dare viewers to beat me"}
    ),
    "commentary_style": PlainName(
        "My stream commentary now {}",
        STREAM_WHY,
        {"current": "talks the usual way", "explainer": "explains what I'm doing"},
    ),
    "overlay_emphasis": PlainName(
        "My stream overlay now shows {}",
        STREAM_WHY,
        {"balanced": "everything evenly", "highscore": "the highscore up front"},
    ),
    "story_intro": PlainName(
        "Before a game's run my stream now {}",
        STREAM_WHY,
        {"off": "goes straight to the run", "on": "plays the hero's story intro"},
    ),
}

import json
from html.parser import HTMLParser

from retrospeedlab.arcade.site import highscore, site_games
from tests.arcade.test_site import ARCADE, node

MUSIC = ARCADE / "music.js"
ROUND, TAKE = "music_comet_courier_r1", "express_lane"
TWO_MINUTES = 120
VIEW = ["variant-view", f"{ROUND}|{TAKE}"]


def goal(name: str) -> list[str]:
    return ["variant-goal", f"{ROUND}|{TAKE}|{name}"]


def progress(playing: bool, muted: bool, level: int) -> str:
    detail = {"playing": playing, "endless": False, "level": level, "muted": muted}
    return f"vote.progressed({json.dumps(detail)})"


def ticks(seconds: int) -> str:
    return f"for (let second = 0; second < {seconds}; second += 1) vote.tick()"


def voted(*steps: str) -> object:
    return node(
        f"(async () => {{ const {{ votes }} = await import('{MUSIC.as_uri()}'); const sent = [];"
        f" const vote = votes('{ROUND}', '{TAKE}', (event, properties) => sent.push([event, properties.cell]));"
        f" {'; '.join(steps)}; return sent }})()"
    )


class MusicRounds(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rounds: list[str | None] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if "data-music-round" in attributes:
            self.rounds.append(attributes["data-music-round"])


def round_on_page(slug: str) -> str | None:
    game = next(game for game in site_games() if game.slug == slug)
    parser = MusicRounds()
    parser.feed(highscore(game))
    return parser.rounds[0]


def test_the_game_page_names_the_music_round_of_its_game_and_none_elsewhere() -> None:
    assert round_on_page("comet_courier") == ROUND
    assert round_on_page("sumspire") == ""


def test_a_campaign_play_started_with_the_music_on_votes_for_its_take() -> None:
    assert voted(progress(False, False, 0), progress(True, False, 0)) == [VIEW]


def test_a_play_started_muted_tracks_nothing_for_the_experiment() -> None:
    assert voted(progress(True, True, 0), ticks(TWO_MINUTES), progress(True, False, 1)) == []


def test_a_play_that_reaches_two_minutes_with_the_music_on_is_kept_once() -> None:
    assert voted(progress(True, False, 0), ticks(TWO_MINUTES * 2)) == [VIEW, goal("kept")]
    assert voted(progress(True, False, 0), ticks(TWO_MINUTES - 1)) == [VIEW]


def test_a_play_muted_during_it_tracks_muted_and_is_never_kept() -> None:
    steps = (progress(True, False, 0), progress(True, True, 0), progress(True, False, 0), ticks(TWO_MINUTES))
    assert voted(*steps) == [VIEW, goal("muted")]


def test_clearing_the_first_level_counts_once_and_a_new_play_votes_again() -> None:
    steps = (progress(True, False, 0), progress(True, False, 1), progress(True, False, 2), progress(False, False, 0))
    assert voted(*steps, progress(True, False, 0)) == [VIEW, goal("cleared"), VIEW]

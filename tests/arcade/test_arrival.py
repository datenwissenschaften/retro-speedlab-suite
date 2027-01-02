import json
from urllib.parse import urlsplit

from retrospeedlab.addresses import GAMES_URL
from retrospeedlab.backend.promotion.dimensions import (
    CTA,
    CTAS,
    DIMENSIONS,
    ENDING,
    ENDINGS,
    HOOK,
    SEPARATOR,
    SHORT_CHOICES,
    choices,
)
from retrospeedlab.experiments import EXPERIMENTS
from retrospeedlab.utm import utm_link
from tests.arcade.test_site import ARCADE, node

ARRIVAL = ARCADE / "arrival.js"
STARTED = "started"
SAVED = "saved"
WWW_TESTS = {"cta_copy", "hero_play", "play_button", "board_cta", "answer_style"}
CARRIED_TESTS = {"hero_text", "share_text", "weekly_line", "game_story"}


def link(experiment: str, variant: str) -> str:
    return f"?utm_source=www&utm_medium=site&utm_campaign={experiment}&utm_content={variant}"


def arrived(*steps: str) -> object:
    return node(
        f"(async () => {{ const {{ arrivalFrom, arrivalGoals, keepArrival }} = await import('{ARRIVAL.as_uri()}');"
        f" const goals = []; const reach = (name) => {{"
        f" for (const goal of arrivalGoals(sessionStorage, name)) goals.push(goal.cell) }};"
        f" const start = () => reach('{STARTED}'); const save = () => reach('{SAVED}');"
        f" {'; '.join(steps)}; return goals }})()"
    )


def keep(search: str) -> str:
    return f"keepArrival(sessionStorage, {json.dumps(search)})"


def test_every_www_test_with_a_started_goal_is_known_to_the_games_site() -> None:
    tests = {name: experiment for name, experiment in EXPERIMENTS.items() if STARTED in experiment.goals}
    assert set(tests) == WWW_TESTS | CARRIED_TESTS
    tests = {name: experiment for name, experiment in tests.items() if name in WWW_TESTS}
    pairs = [(name, variant) for name, experiment in tests.items() for variant in experiment.variants]
    found = node(
        f"(async () => {{ const {{ arrivalFrom }} = await import('{ARRIVAL.as_uri()}');"
        f" return {json.dumps([link(*pair) for pair in pairs])}.map((search) => arrivalFrom(search)) }})()"
    )
    assert found == [[{"experiment": name, "variant": variant}] for name, variant in pairs]


def test_a_game_started_after_a_www_test_link_counts_once_as_its_started_goal() -> None:
    assert arrived(keep(link("cta_copy", "beat_the_ai")), "start()", "start()") == ["cta_copy|beat_the_ai|started"]


def test_the_arrival_outlives_the_page_it_landed_on() -> None:
    steps = (keep(link("board_cta", "beat")), keep("?vs=12-0123456789abcdef"), "start()")
    assert arrived(*steps) == ["board_cta|beat|started"]


def test_a_new_link_from_www_counts_its_own_start() -> None:
    steps = (keep(link("play_button", "race")), "start()", keep(link("play_button", "current")), "start()")
    assert arrived(*steps) == ["play_button|race|started", "play_button|current|started"]


def test_links_that_are_not_a_www_test_count_nothing() -> None:
    searches = (
        "",
        "?utm_source=bluesky&utm_campaign=cta_copy&utm_content=beat_the_ai",
        link("record", "comet_courier"),
        link("cta_copy", "unknown"),
        link("constructor", "beat"),
    )
    assert arrived(*(keep(search) for search in searches), "start()") == []


def test_every_www_test_that_leads_to_the_games_scores_saved_runs() -> None:
    found = {name for name, experiment in EXPERIMENTS.items() if experiment.goals[1:] == (STARTED, SAVED)}
    assert found == WWW_TESTS | CARRIED_TESTS


def test_every_hero_text_variant_rides_along_on_a_www_test_link() -> None:
    searches = [f"{link('board_cta', 'beat')}&hero_text={variant}" for variant in EXPERIMENTS["hero_text"].variants]
    found = node(
        f"(async () => {{ const {{ arrivalFrom }} = await import('{ARRIVAL.as_uri()}');"
        f" return {json.dumps(searches)}.map((search) => arrivalFrom(search)) }})()"
    )
    assert found == [
        [{"experiment": "board_cta", "variant": "beat"}, {"experiment": "hero_text", "variant": variant}]
        for variant in EXPERIMENTS["hero_text"].variants
    ]


def test_a_game_started_and_a_run_saved_after_the_hero_count_for_the_hero_text_and_the_link_test() -> None:
    steps = (keep(f"{link('hero_play', 'play_free')}&hero_text=challenge"), "start()", "save()", "start()")
    assert arrived(*steps) == [
        "hero_play|play_free|started",
        "hero_text|challenge|started",
        "hero_play|play_free|saved",
        "hero_text|challenge|saved",
    ]


def test_a_hero_text_variant_alone_counts_for_the_hero_text() -> None:
    assert arrived(keep("?hero_text=current"), "start()") == ["hero_text|current|started"]


def test_a_friend_who_plays_from_a_shared_run_counts_for_the_share_text_it_was_shared_with() -> None:
    shared = "?vs=12-0123456789abcdef&utm_source=share&utm_campaign=highscore&share_text=dare"
    assert arrived(keep(shared), "start()", "save()") == ["share_text|dare|started", "share_text|dare|saved"]


def test_a_game_started_from_the_tickers_weekly_challenge_counts_for_its_weekly_line() -> None:
    assert arrived(keep("?weekly_line=deadline"), "start()", "save()") == [
        "weekly_line|deadline|started",
        "weekly_line|deadline|saved",
    ]


def test_a_game_started_from_a_www_game_page_counts_for_its_game_story_arm() -> None:
    steps = (keep(f"{link('play_button', 'race')}&game_story=story"), "start()")
    assert arrived(*steps) == ["play_button|race|started", "game_story|story|started"]


def test_an_unknown_hero_text_variant_counts_nothing() -> None:
    assert arrived(keep(f"{link('cta_copy', 'beat_the_ai')}&hero_text=unknown"), "start()") == [
        "cta_copy|beat_the_ai|started"
    ]


def test_a_run_saved_after_a_www_test_link_counts_once_as_its_saved_goal() -> None:
    steps = (keep(link("hero_play", "race_the_ai")), "start()", "save()", "save()", "start()")
    assert arrived(*steps) == ["hero_play|race_the_ai|started", "hero_play|race_the_ai|saved"]


def test_a_saved_run_without_a_www_test_link_counts_nothing() -> None:
    assert arrived(keep("?utm_source=bluesky&utm_campaign=record"), "save()") == []


def promoted(channel: str, dimensions: dict[str, str]) -> str:
    content = SEPARATOR.join(dimensions[name] for name in DIMENSIONS if name in dimensions)
    return urlsplit(utm_link(f"{GAMES_URL}/sumspire/", channel, "record", content)).query


def first_arms(choices: dict[str, tuple[str, ...]]) -> dict[str, str]:
    return {name: arms[0] for name, arms in choices.items()}


def test_every_promotion_call_to_action_is_known_to_the_games_site() -> None:
    posts = [("bluesky", first_arms(choices(True)) | {CTA: cta}, "bluesky_cta", cta) for cta in CTAS] + [
        ("youtube", first_arms(SHORT_CHOICES) | {ENDING: ending}, "youtube_ending", ending) for ending in ENDINGS
    ]
    found = node(
        f"(async () => {{ const {{ arrivalFrom }} = await import('{ARRIVAL.as_uri()}');"
        f" return {json.dumps(['?' + promoted(channel, dimensions) for channel, dimensions, _, _ in posts])}"
        f".map((search) => arrivalFrom(search)) }})()"
    )
    assert found == [[{"experiment": experiment, "variant": variant}] for _, _, experiment, variant in posts]


def test_a_game_started_and_a_run_saved_after_a_promotion_link_count_for_its_call_to_action() -> None:
    search = "?" + promoted("youtube", {HOOK: "number", ENDING: "race"})
    assert arrived(keep(search), "start()", "save()", "start()") == [
        "youtube_ending|race|started",
        "youtube_ending|race|saved",
    ]


def test_a_promotion_link_without_its_dimensions_counts_nothing() -> None:
    searches = (
        "?utm_source=bluesky&utm_campaign=record&utm_content=record:sumspire:1",
        "?utm_source=bluesky&utm_campaign=record&utm_content=race",
        "?utm_source=youtube&utm_campaign=record&utm_content=number-none",
    )
    assert arrived(*(keep(search) for search in searches), "start()") == []


def card_starts(*steps: str) -> object:
    return node(
        f"(async () => {{ const {{ keepRankArrival, keepRankClick, rankStart }} = await import('{ARRIVAL.as_uri()}');"
        f" const cells = []; const click = (cell) => keepRankClick(sessionStorage, cell);"
        f" const start = () => {{ const cell = rankStart(sessionStorage); if (cell !== null) cells.push(cell) }};"
        f" {'; '.join(steps)}; return cells }})()"
    )


def test_a_game_started_after_a_games_card_click_counts_once_for_the_card() -> None:
    steps = ("click('games_cards|adaptive|drumfort')", "start()", "start()")
    assert card_starts(*steps) == ["games_cards|adaptive|drumfort"]


def test_the_newest_games_card_click_gets_the_start() -> None:
    steps = ("click('games_cards|holdout|drumfort')", "click('games_cards|holdout|sumspire')", "start()")
    assert card_starts(*steps) == ["games_cards|holdout|sumspire"]


def test_a_game_started_without_a_games_card_click_counts_for_no_card() -> None:
    assert card_starts("start()") == []


def ranked_arrival(search: str, *steps: str) -> object:
    return card_starts(f"keepRankArrival(sessionStorage, {json.dumps(search)})", *steps)


def test_a_game_started_after_the_home_pages_games_link_counts_for_its_section() -> None:
    assert ranked_arrival("?home_sections=holdout", "start()", "start()") == ["home_sections|holdout|boards"]


def test_a_games_card_click_after_the_home_pages_link_gets_the_start() -> None:
    steps = ("click('games_cards|adaptive|drumfort')", "start()")
    assert ranked_arrival("?home_sections=adaptive", *steps) == ["games_cards|adaptive|drumfort"]


def test_a_home_page_link_with_an_unknown_arm_counts_for_no_section() -> None:
    assert ranked_arrival("?home_sections=bogus", "start()") == []

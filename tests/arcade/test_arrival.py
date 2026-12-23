import json

from retrospeedlab.experiments import EXPERIMENTS
from tests.arcade.test_site import ARCADE, node

ARRIVAL = ARCADE / "arrival.js"
STARTED = "started"


def link(experiment: str, variant: str) -> str:
    return f"?utm_source=www&utm_medium=site&utm_campaign={experiment}&utm_content={variant}"


def arrived(*steps: str) -> object:
    return node(
        f"(async () => {{ const {{ arrivalFrom, keepArrival, startedGoal }} = await import('{ARRIVAL.as_uri()}');"
        f" const goals = []; const start = () => {{ const goal = startedGoal(sessionStorage);"
        f" if (goal !== null) goals.push(goal.cell) }}; {'; '.join(steps)}; return goals }})()"
    )


def keep(search: str) -> str:
    return f"keepArrival(sessionStorage, {json.dumps(search)})"


def test_every_www_test_with_a_started_goal_is_known_to_the_games_site() -> None:
    tests = {name: experiment for name, experiment in EXPERIMENTS.items() if STARTED in experiment.goals}
    assert set(tests) == {"cta_copy", "hero_play", "play_button", "board_cta"}
    pairs = [(name, variant) for name, experiment in tests.items() for variant in experiment.variants]
    found = node(
        f"(async () => {{ const {{ arrivalFrom }} = await import('{ARRIVAL.as_uri()}');"
        f" return {json.dumps([link(*pair) for pair in pairs])}.map((search) => arrivalFrom(search)) }})()"
    )
    assert found == [{"experiment": name, "variant": variant} for name, variant in pairs]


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

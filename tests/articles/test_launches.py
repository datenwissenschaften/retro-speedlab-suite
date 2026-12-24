import json
from datetime import date
from pathlib import Path

import httpx
import pytest
import respx
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.articles.launches import (
    LAUNCHES,
    LAUNCHES_FILE,
    Launch,
    launch_next,
    launch_prompt,
    public_readme,
)
from retrospeedlab.articles.topics import FREE_TOPIC
from retrospeedlab.articles.writer import prompt

scenarios("features/launches.feature")

OPS_GATE = LAUNCHES[0]


class Studio:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.private: set[str] = set()
        self.drafted: list[tuple[str, str]] = []

    def readme(self, launch: Launch) -> str | None:
        return None if launch.name in self.private else f"# {launch.name}\n\nWhat {launch.name} does."

    def write(self, launch: Launch, readme: str) -> str:
        self.drafted.append((launch.name, readme))
        return f"launching-{launch.name}"


def names(listed: str) -> list[str]:
    return listed.split(", ")


@pytest.fixture
def studio(tmp_path: Path) -> Studio:
    return Studio(tmp_path / "articles")


@given("every repository is public")
def every_repository_is_public(studio: Studio) -> None:
    studio.private = set()


@given(parsers.parse("{listed} are launched"))
def already_launched(studio: Studio, listed: str) -> None:
    studio.folder.mkdir(parents=True)
    (studio.folder / LAUNCHES_FILE).write_text(json.dumps(names(listed)), encoding="utf-8")


@given(parsers.parse("{name} is not public yet"))
def not_public(studio: Studio, name: str) -> None:
    studio.private.add(name)


@when(parsers.parse("{name} goes public"))
def goes_public(studio: Studio, name: str) -> None:
    studio.private.discard(name)


@when(parsers.parse("the launch run comes on {day}"))
def launch_run(studio: Studio, day: str) -> None:
    launch_next(studio.folder, date.fromisoformat(day), studio.readme, studio.write)


@then(parsers.parse("the drafted launches are {listed}"))
def drafted_launches(studio: Studio, listed: str) -> None:
    assert [name for name, _ in studio.drafted] == names(listed)


@then("each draft was written from its own README")
def written_from_readme(studio: Studio) -> None:
    assert all(readme.startswith(f"# {name}\n") for name, readme in studio.drafted)


@then(parsers.parse("{name} is recorded as launched"))
def recorded(studio: Studio, name: str) -> None:
    assert json.loads((studio.folder / LAUNCHES_FILE).read_text(encoding="utf-8")) == [name]


@then("no launch is drafted")
def nothing_drafted(studio: Studio) -> None:
    assert studio.drafted == []


def test_the_launches_run_in_order_twice_a_week_from_ops_gate_to_agentic_data_analyst() -> None:
    assert [launch.name for launch in LAUNCHES] == [
        "ops-gate",
        "kanso-runner",
        "repo-steward",
        "experimentation-toolkit",
        "agentic-data-analyst",
    ]
    days = [launch.earliest for launch in LAUNCHES]
    assert days == sorted(days)
    assert all(later.isocalendar()[:2] != earlier.isocalendar()[:2] for earlier, later in zip(days, days[2:]))
    assert all(launch.url.startswith("https://github.com/datenwissenschaften/") for launch in LAUNCHES)


@respx.mock
def test_a_readme_github_does_not_serve_means_the_repository_is_not_public_and_other_failures_stop_the_run() -> None:
    respx.get(OPS_GATE.readme).mock(return_value=httpx.Response(200, text="# ops-gate"))
    assert public_readme(OPS_GATE) == "# ops-gate"
    respx.get(OPS_GATE.readme).mock(return_value=httpx.Response(404))
    assert public_readme(OPS_GATE) is None
    respx.get(OPS_GATE.readme).mock(return_value=httpx.Response(503))
    with pytest.raises(httpx.HTTPStatusError):
        public_readme(OPS_GATE)


def test_the_launch_prompt_names_the_repository_and_holds_its_readme_the_facts_and_the_weekly_writing_rules() -> None:
    request = launch_prompt(OPS_GATE, "# ops-gate\n\nRead verbs run at once.", ["An older article"], '{"runs":1}')

    assert "ops-gate" in request and OPS_GATE.url in request
    assert "Read verbs run at once." in request and '{"runs":1}' in request and "- An older article" in request
    assert "{" + "writing}" not in request and "{" + "figure_style}" not in request
    shared = "Write like the owner"
    assert shared in request and shared in prompt([], "{}", "", 30, FREE_TOPIC)

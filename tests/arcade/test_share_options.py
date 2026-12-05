import json
import shutil
import subprocess
from pathlib import Path
from typing import cast

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.arcade import site

scenarios("features/share_options.feature")

SHARE = Path(site.__file__).with_name("share.js")
SHARE_URL = "https://api.retrospeedlab.com/share/comet_courier/runs/signed"
BROWSERS = {"with": "{ share: async () => undefined }", "without": "{}"}

Option = dict[str, object]


def node(script: str) -> object:
    executable = shutil.which("node")
    if executable is None:
        pytest.skip("the share tests need node on the PATH")
    prelude = f"import {{ shareOptions }} from '{SHARE.as_uri()}';"
    command = [executable, "--input-type=module", "-e", f"{prelude} console.log(JSON.stringify({script}))"]
    return json.loads(subprocess.run(command, check=True, capture_output=True, text=True).stdout)


@given(parsers.parse("a browser {kind} a share sheet"), target_fixture="browser")
def browser(kind: str) -> str:
    return BROWSERS[kind]


@when(
    parsers.parse('the {card} card of {game} is offered for sharing as "{text}"'),
    target_fixture="options",
)
def offered(browser: str, card: str, game: str, text: str) -> list[Option]:
    shared = json.dumps({"game": game, "card": card, "url": SHARE_URL, "text": text})
    options = node(f"shareOptions({browser}, {shared})")
    assert isinstance(options, list)
    return cast(list[Option], options)


@then(parsers.parse("the channels are {channels}"))
def channels(options: list[Option], channels: str) -> None:
    assert [option["channel"] for option in options] == channels.replace(" and ", ", ").split(", ")


@then(parsers.parse('every option is counted as the Umami event "{event}" for {game} and the {card} card'))
def counted(options: list[Option], event: str, game: str, card: str) -> None:
    for option in options:
        assert option["event"] == event
        assert option["data"] == {"game": game, "channel": option["channel"], "card": card}


@then(parsers.parse('{channel} opens "{address}"'))
def opens(options: list[Option], channel: str, address: str) -> None:
    assert {option["channel"]: option["href"] for option in options}[channel] == address

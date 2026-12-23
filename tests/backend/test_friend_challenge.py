import base64

import httpx
from pytest_bdd import given, parsers, scenarios, then, when

from .test_highscores import GAME_URL, WINNING_FRAME, client
from .test_share import covers, meta, saved

scenarios("features/friend_challenge.feature")

__all__ = ["covers"]

GHOSTS = "/ghosts/comet_courier/runs"


@given(parsers.parse('"{name}" saved a run of {frames:d} frames on Comet Courier'), target_fixture="run")
def saved_run(name: str, frames: int) -> str:
    return saved(name, frames, "1.0.0")


@given(parsers.parse('"{name}" saved a run of {frames:d} frames on its earlier version'), target_fixture="earlier")
def earlier_run(name: str, frames: int) -> str:
    return saved(name, frames, "0.9.0")


@when("a friend opens her share link", target_fixture="page")
def share_link(run: str) -> str:
    return client.get(f"/share/comet_courier/highscores/{run}").text


@then("it sends them to the game page with her run as vs")
def to_the_game(page: str, run: str) -> None:
    assert meta(page, "refresh").startswith(f"0; url={GAME_URL}/?vs={run}&utm_source=share&")


@then(parsers.parse('the ghost of her run names "{name}" with {frames:d} frames and her inputs'))
def ghost(run: str, name: str, frames: int) -> None:
    shared = client.get(f"{GHOSTS}/{run}").json()
    assert (shared["name"], shared["frames"]) == (name, frames)
    assert base64.b64decode(shared["inputs"]) == bytes(frames - 1) + WINNING_FRAME


@then("no ghost is found for a guessed key, for her run on another game or for the earlier run")
def not_found(run: str, earlier: str) -> None:
    guessed = f"{run.split('-')[0]}-{'0' * 16}"
    paths = [f"{GHOSTS}/{guessed}", f"/ghosts/blinkwisp/runs/{run}", f"{GHOSTS}/{earlier}"]
    assert [client.get(path).status_code for path in paths] == [httpx.codes.NOT_FOUND] * len(paths)


@then("a key that is no run key is refused")
def refused(run: str) -> None:
    keys = ["1", f"{'9' * 20}-{run.split('-')[1]}", f"{run}0"]
    assert [client.get(f"{GHOSTS}/{key}").status_code for key in keys] == [httpx.codes.UNPROCESSABLE_ENTITY] * 3
